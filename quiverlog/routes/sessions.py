import os
from datetime import date

from flask import Blueprint, abort, current_app, flash, redirect, render_template, request, url_for
from flask_login import current_user, login_required
from sqlalchemy import func

from quiverlog.extensions import db
from quiverlog.forms import EmptyForm, ShootingSessionForm
from quiverlog.models import Pass, ShootingSession
from quiverlog.stats import goal_progress, pass_summary, session_totals

bp = Blueprint("sessions", __name__, url_prefix="/sessions")


def _get_session(session_id: int) -> ShootingSession:
    s = db.session.get(ShootingSession, session_id)
    if s is None or s.user_id != current_user.id:
        abort(404)
    return s


def _remove_pass_photos_for_session(s: ShootingSession) -> None:
    folder = current_app.config["UPLOAD_FOLDER"]
    for p in s.passes.all():
        if not p.photo_path:
            continue
        full = os.path.join(folder, p.photo_path)
        if os.path.isfile(full):
            try:
                os.remove(full)
            except OSError:
                pass


@bp.route("/")
@login_required
def session_list():
    items = (
        ShootingSession.query.filter_by(user_id=current_user.id)
        .order_by(ShootingSession.created_at.desc())
        .all()
    )
    return render_template("sessions/list.html", sessions=items)


@bp.route("/new", methods=["GET", "POST"])
@login_required
def session_new():
    form = ShootingSessionForm()
    if request.method == "GET" and not form.is_submitted():
        form.session_date.data = date.today()
    if form.validate_on_submit():
        s = ShootingSession(
            user_id=current_user.id,
            title=(form.title.data or "").strip() or None,
            session_date=form.session_date.data,
            venue=form.venue.data,
            target_size=form.target_size.data,
            target_size_note=(form.target_size_note.data or "").strip() or None,
            distance_m=form.distance_m.data,
            arrows_per_pass=form.arrows_per_pass.data,
            goal_type=form.goal_type.data,
            goal_value=(
                0.0
                if form.goal_type.data == "record_average"
                else float(form.goal_value.data)
            ),
            status="active",
        )
        db.session.add(s)
        db.session.commit()
        flash("Session created. Add your first pass when ready.", "success")
        return redirect(url_for("sessions.session_detail", session_id=s.id))
    return render_template("sessions/new.html", form=form)


@bp.route("/<int:session_id>")
@login_required
def session_detail(session_id):
    s = _get_session(session_id)
    passes = s.passes.order_by(Pass.sequence).all()
    pass_summaries = {p.id: pass_summary(p) for p in passes}
    totals = session_totals(s)
    goal = goal_progress(s, totals)
    complete_form = EmptyForm(prefix="c")
    reopen_form = EmptyForm(prefix="r")
    new_pass_form = EmptyForm(prefix="n")
    delete_form = EmptyForm(prefix="d")
    pass_delete_form = EmptyForm(prefix="pd")
    return render_template(
        "sessions/detail.html",
        shooting_session=s,
        passes=passes,
        pass_summaries=pass_summaries,
        totals=totals,
        goal=goal,
        complete_form=complete_form,
        reopen_form=reopen_form,
        new_pass_form=new_pass_form,
        delete_form=delete_form,
        pass_delete_form=pass_delete_form,
        pass_delete_form_action="",
    )


@bp.route("/<int:session_id>/complete", methods=["POST"])
@login_required
def session_complete(session_id):
    s = _get_session(session_id)
    s.status = "completed"
    db.session.commit()
    flash("Session marked complete.", "info")
    return redirect(url_for("sessions.session_detail", session_id=s.id))


@bp.route("/<int:session_id>/reopen", methods=["POST"])
@login_required
def session_reopen(session_id):
    s = _get_session(session_id)
    s.status = "active"
    db.session.commit()
    flash("Session reopened.", "info")
    return redirect(url_for("sessions.session_detail", session_id=s.id))


@bp.route("/<int:session_id>/delete", methods=["POST"])
@login_required
def session_delete(session_id):
    s = _get_session(session_id)
    form = EmptyForm(prefix="d")
    if not form.validate_on_submit():
        flash("Could not delete session.", "error")
        return redirect(url_for("sessions.session_detail", session_id=session_id))
    _remove_pass_photos_for_session(s)
    db.session.delete(s)
    db.session.commit()
    flash("Session deleted.", "info")
    return redirect(url_for("sessions.session_list"))


@bp.route("/<int:session_id>/passes/new", methods=["POST"])
@login_required
def pass_new(session_id):
    s = _get_session(session_id)
    if s.status != "active":
        flash("Cannot add passes to a completed session.", "error")
        return redirect(url_for("sessions.session_detail", session_id=s.id))
    max_seq = (
        db.session.query(func.max(Pass.sequence))
        .filter(Pass.shooting_session_id == s.id)
        .scalar()
    )
    seq = (max_seq or 0) + 1
    p = Pass(
        shooting_session_id=s.id,
        sequence=seq,
        arrows_planned=s.arrows_per_pass,
    )
    db.session.add(p)
    db.session.commit()
    return redirect(url_for("passes.pass_score", pass_id=p.id))
