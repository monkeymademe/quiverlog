from flask_wtf import FlaskForm
from flask_wtf.file import FileAllowed, FileField
from datetime import date

from wtforms import (
    BooleanField,
    DateField,
    FloatField,
    IntegerField,
    PasswordField,
    SelectField,
    StringField,
    SubmitField,
    TextAreaField,
)
from wtforms.validators import DataRequired, NumberRange, Optional, Length, ValidationError


class LoginForm(FlaskForm):
    username = StringField("Username", validators=[DataRequired(), Length(max=80)])
    password = PasswordField("Password", validators=[DataRequired()])
    submit = SubmitField("Log in")


class RegisterForm(FlaskForm):
    username = StringField("Username", validators=[DataRequired(), Length(min=2, max=80)])
    password = PasswordField("Password", validators=[DataRequired(), Length(min=6)])
    submit = SubmitField("Register")


TARGET_SIZE_CHOICES = [
    ("40cm", "40 cm"),
    ("60cm", "60 cm"),
    ("80cm", "80 cm"),
    ("122cm", "122 cm"),
    ("custom", "Custom / other"),
]

GOAL_TYPE_CHOICES = [
    ("total_arrows", "Shoot a total number of arrows"),
    ("session_total_rings", "Reach a ring count"),
    ("record_average", "Record average per session (no target)"),
]

VENUE_CHOICES = [
    ("outdoor", "Outdoor"),
    ("indoor", "Indoor"),
]


class ShootingSessionForm(FlaskForm):
    title = StringField("Title (optional)", validators=[Optional(), Length(max=200)])
    session_date = DateField(
        "Session date",
        format="%Y-%m-%d",
        validators=[DataRequired()],
        render_kw={"type": "date"},
    )
    venue = SelectField("Venue", choices=VENUE_CHOICES, validators=[DataRequired()])
    target_size = SelectField("Target size", choices=TARGET_SIZE_CHOICES, validators=[DataRequired()])
    target_size_note = StringField(
        "Custom target note",
        validators=[Optional(), Length(max=200)],
    )
    distance_m = FloatField("Distance (m)", validators=[DataRequired(), NumberRange(min=0.5, max=200)])
    arrows_per_pass = IntegerField(
        "Arrows per pass",
        validators=[DataRequired(), NumberRange(min=1, max=120)],
    )
    goal_type = SelectField("Goal type", choices=GOAL_TYPE_CHOICES, validators=[DataRequired()])
    goal_value = FloatField(
        "Target value",
        validators=[Optional(), NumberRange(min=0.01)],
    )
    submit = SubmitField("Create session")

    def validate_goal_value(self, field):
        if self.goal_type.data == "record_average":
            return
        if field.data is None:
            raise ValidationError("Enter a target for this goal.")
        if field.data < 0.01:
            raise ValidationError("Target must be greater than zero.")

    def validate_target_size_note(self, field):
        if self.target_size.data == "custom" and not (field.data or "").strip():
            raise ValidationError("Add a note for custom target size.")


class PassPhotoForm(FlaskForm):
    photo = FileField(
        "Photo",
        validators=[
            Optional(),
            FileAllowed(["jpg", "jpeg", "png", "webp"], "Images only."),
        ],
        render_kw={
            "accept": "image/jpeg,image/png,image/webp,.jpg,.jpeg,.png,.webp",
            "class": "file-upload-input",
        },
    )
    submit = SubmitField("Upload")


class EmptyForm(FlaskForm):
    submit = SubmitField("OK")


class ArrowsPlannedForm(FlaskForm):
    arrows_planned = IntegerField(
        "Arrows for this pass",
        validators=[DataRequired(), NumberRange(min=1, max=120)],
    )
    submit = SubmitField("Update")
