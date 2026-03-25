import os
import secrets

from flask import (
    Blueprint,
    abort,
    current_app,
    flash,
    jsonify,
    redirect,
    render_template,
    request,
    send_from_directory,
    url_for,
)
from flask_login import current_user, login_required
from werkzeug.utils import secure_filename

from quiverlog.extensions import db
from quiverlog.forms import ArrowsPlannedForm, EmptyForm, PassPhotoForm
from quiverlog.models import ArrowScore, Pass
from quiverlog.stats import pass_summary, goal_progress, session_totals

bp = Blueprint("passes", __name__)


def _renumber_pass_shots(p: Pass) -> None:
    """Assign contiguous shot_index 0..n-1.

    Flush delete before calling so p.scores does not still see removed rows.
    Two-phase bump avoids SQLite UNIQUE(pass_id, shot_index) violations on batched UPDATEs.
    """
    rows = p.scores.order_by(ArrowScore.shot_index).all()
    if not rows:
        return
    temp_offset = 1_000_000
    for r in rows:
        r.shot_index += temp_offset
    db.session.flush()
    for i, r in enumerate(rows):
        r.shot_index = i
    db.session.flush()


def _get_pass(pass_id: int) -> Pass:
    p = db.session.get(Pass, pass_id)
    if p is None:
        abort(404)
    sess = p.shooting_session
    if sess.user_id != current_user.id:
        abort(404)
    return p


def _remove_pass_photo_file(p: Pass) -> None:
    if not p.photo_path:
        return
    folder = current_app.config["UPLOAD_FOLDER"]
    full = os.path.join(folder, p.photo_path)
    if os.path.isfile(full):
        try:
            os.remove(full)
        except OSError:
            pass


def _scores_display_order(rows: list) -> list:
    """Highest ring first; inner 10 before plain 10; miss (0) last."""
    return sorted(rows, key=lambda sc: (-sc.rings, not sc.is_inner_ten, sc.shot_index))


def _allowed_ext(filename: str) -> bool:
    if "." not in filename:
        return False
    ext = filename.rsplit(".", 1)[1].lower()
    return ext in current_app.config.get("ALLOWED_IMAGE_EXTENSIONS", set())


def _wants_ring_ajax():
    return request.headers.get("X-Requested-With") == "XMLHttpRequest"


def _json_after_score_mutation(p: Pass, *, ajax_ctx: str) -> dict:
    scores_chrono = p.scores.order_by(ArrowScore.shot_index).all()
    scores_display = _scores_display_order(scores_chrono)
    n = len(scores_chrono)
    planned = p.arrows_planned
    remaining = max(0, planned - n)
    ring_mode = "score" if ajax_ctx == "score" else ""
    ring_html = render_template(
        "passes/_ring_list_block.html",
        pass_row=p,
        shooting_session=p.shooting_session,
        scores=scores_display,
        ring_list_extra_class=(" score-page-ring-list" if ring_mode == "score" else ""),
        ring_delete_mode=ring_mode,
    )
    out = {
        "ok": True,
        "ring_html": ring_html,
        "filled": n,
        "planned": planned,
        "remaining": remaining,
    }
    return out


@bp.route("/passes/<int:pass_id>")
@login_required
def pass_detail(pass_id):
    p = _get_pass(pass_id)
    s = p.shooting_session
    summary = pass_summary(p)
    session_summary = session_totals(s)
    goal = goal_progress(s, session_summary)
    photo_form = PassPhotoForm()
    arrows_form = ArrowsPlannedForm(arrows_planned=p.arrows_planned)
    scores_chrono = p.scores.order_by(ArrowScore.shot_index).all()
    scores = _scores_display_order(scores_chrono)
    done = summary.count >= p.arrows_planned
    return render_template(
        "passes/detail.html",
        pass_row=p,
        shooting_session=s,
        summary=summary,
        session_summary=session_summary,
        goal=goal,
        scores=scores,
        photo_form=photo_form,
        arrows_form=arrows_form,
        scoring_done=done,
        pass_delete_form=EmptyForm(prefix="pd"),
        pass_delete_form_action=url_for("passes.pass_delete", pass_id=p.id),
    )


@bp.route("/passes/<int:pass_id>/delete", methods=["POST"])
@login_required
def pass_delete(pass_id):
    p = _get_pass(pass_id)
    form = EmptyForm(prefix="pd")
    if not form.validate_on_submit():
        flash("Could not delete pass.", "error")
        return redirect(url_for("passes.pass_detail", pass_id=pass_id))
    s = p.shooting_session
    sid = s.id
    others = [x for x in s.passes.order_by(Pass.sequence).all() if x.id != p.id]
    _remove_pass_photo_file(p)
    db.session.delete(p)
    db.session.flush()
    for i, op in enumerate(others, start=1):
        op.sequence = i
    db.session.commit()
    flash("Pass deleted.", "info")
    return redirect(url_for("sessions.session_detail", session_id=sid))


@bp.route("/passes/<int:pass_id>/score", methods=["GET", "POST"])
@login_required
def pass_score(pass_id):
    p = _get_pass(pass_id)
    s = p.shooting_session
    if s.status != "active":
        flash("This session is complete.", "error")
        return redirect(url_for("passes.pass_detail", pass_id=p.id))

    # Heal gaps in shot_index (e.g. after deletes) so next index is always len(rows).
    _renumber_pass_shots(p)
    db.session.commit()
    existing = p.scores.order_by(ArrowScore.shot_index).all()
    n = len(existing)
    remaining = p.arrows_planned - n

    if request.method == "POST":
        if remaining <= 0:
            flash("This pass is already full.", "info")
            return redirect(url_for("passes.pass_detail", pass_id=p.id))
        rings = request.form.get("rings", type=int)
        inner = request.form.get("inner_ten") == "1"
        if rings is None or rings < 0 or rings > 10:
            flash("Invalid score.", "error")
            return redirect(url_for("passes.pass_score", pass_id=p.id))
        if rings != 10:
            inner = False
        row = ArrowScore(pass_id=p.id, shot_index=n, rings=rings, is_inner_ten=inner)
        db.session.add(row)
        db.session.commit()
        new_remaining = p.arrows_planned - (n + 1)
        if new_remaining <= 0:
            flash("Pass complete.", "success")
            return redirect(url_for("passes.pass_detail", pass_id=p.id))
        return redirect(url_for("passes.pass_score", pass_id=p.id))

    return render_template(
        "passes/score.html",
        pass_row=p,
        shooting_session=s,
        remaining=remaining,
        filled=n,
        planned=p.arrows_planned,
        scores=_scores_display_order(existing),
    )


@bp.route("/passes/<int:pass_id>/end", methods=["POST"])
@login_required
def pass_end_early(pass_id):
    """Return to pass detail without changing arrows_planned (counts stay as recorded)."""
    p = _get_pass(pass_id)
    if p.shooting_session.status != "active":
        flash("Cannot change scores on a completed session.", "error")
        return redirect(url_for("passes.pass_detail", pass_id=p.id))
    return redirect(url_for("passes.pass_detail", pass_id=p.id))


@bp.route("/passes/<int:pass_id>/arrows", methods=["POST"])
@login_required
def pass_update_arrows(pass_id):
    p = _get_pass(pass_id)
    if p.shooting_session.status != "active":
        flash("Session is complete.", "error")
        return redirect(url_for("passes.pass_detail", pass_id=p.id))
    n = p.scores.count()
    form = ArrowsPlannedForm()
    if form.validate_on_submit():
        nb = form.arrows_planned.data
        if nb < n:
            flash(
                "Cannot set arrows below how many you have already scored for this pass.",
                "error",
            )
        else:
            p.arrows_planned = nb
            db.session.commit()
            flash("Arrows for this pass updated.", "success")
    else:
        flash("Invalid arrow count.", "error")
    return redirect(url_for("passes.pass_detail", pass_id=p.id))


@bp.route("/passes/<int:pass_id>/scores/<int:score_id>/delete", methods=["POST"])
@login_required
def pass_delete_score(pass_id, score_id):
    p = _get_pass(pass_id)
    if p.shooting_session.status != "active":
        if _wants_ring_ajax():
            return jsonify(ok=False, error="Session is complete."), 403
        flash("Cannot change scores on a completed session.", "error")
        return redirect(url_for("passes.pass_detail", pass_id=p.id))
    row = db.session.get(ArrowScore, score_id)
    if row is None or row.pass_id != p.id:
        if _wants_ring_ajax():
            return jsonify(ok=False, error="Not found."), 404
        abort(404)
    db.session.delete(row)
    db.session.flush()
    _renumber_pass_shots(p)
    db.session.commit()

    ajax_ctx = request.form.get("ajax_context") or ""

    if _wants_ring_ajax():
        return jsonify(_json_after_score_mutation(p, ajax_ctx=ajax_ctx))

    if request.form.get("return_to") == "score":
        return redirect(url_for("passes.pass_score", pass_id=p.id))
    return redirect(url_for("passes.pass_detail", pass_id=p.id))


@bp.route("/passes/<int:pass_id>/photo", methods=["POST"])
@login_required
def pass_photo(pass_id):
    p = _get_pass(pass_id)
    form = PassPhotoForm()
    if not form.validate_on_submit():
        flash("Invalid upload.", "error")
        return redirect(url_for("passes.pass_detail", pass_id=p.id))
    file = form.photo.data
    if not file or not file.filename:
        flash("No file selected.", "error")
        return redirect(url_for("passes.pass_detail", pass_id=p.id))
    if not _allowed_ext(file.filename):
        flash("Use PNG, JPG, or WebP.", "error")
        return redirect(url_for("passes.pass_detail", pass_id=p.id))
    ext = secure_filename(file.filename.rsplit(".", 1)[1].lower())
    safe_base = f"{p.id}_{secrets.token_hex(8)}.{ext}"
    folder = current_app.config["UPLOAD_FOLDER"]
    path = os.path.join(folder, safe_base)
    file.save(path)
    if p.photo_path:
        _remove_pass_photo_file(p)
    p.photo_path = safe_base
    db.session.commit()
    flash("Photo saved.", "success")
    return redirect(url_for("passes.pass_detail", pass_id=p.id))


@bp.route("/passes/<int:pass_id>/image")
@login_required
def pass_image(pass_id):
    p = _get_pass(pass_id)
    if not p.photo_path:
        abort(404)
    return send_from_directory(
        current_app.config["UPLOAD_FOLDER"],
        p.photo_path,
        max_age=3600,
    )
