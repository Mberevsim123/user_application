from flask_wtf import FlaskForm
from wtforms import StringField, TextAreaField, FileField, BooleanField, IntegerField, SelectField, DateField, \
    SelectMultipleField
from wtforms.validators import DataRequired, Optional, URL, Length


class ProjectForm(FlaskForm):
    title = StringField('Title', validators=[
        DataRequired(message='Title is required'),
        Length(min=3, max=150, message='Title must be between 3 and 150 characters')
    ])
    summary = StringField('Summary', validators=[
        DataRequired(message='Summary is required'),
        Length(max=255, message='Summary must be less than 255 characters')
    ])
    description = TextAreaField('Description', validators=[
        DataRequired(message='Description is required')
    ])
    status = SelectField('Status', choices=[
        ('draft', 'Draft'),
        ('published', 'Published'),
        ('archived', 'Archived')
    ], validators=[DataRequired()])
    is_featured = BooleanField('Featured Project')
    display_order = IntegerField('Display Order', default=0)
    completion_date = DateField('Completion Date', validators=[Optional()])

    live_demo_url = StringField('Live Demo URL', validators=[Optional(), URL()])
    github_url = StringField('GitHub URL', validators=[Optional(), URL()])
    documentation_url = StringField('Documentation URL', validators=[Optional(), URL()])
    video_url = StringField('Video URL', validators=[Optional(), URL()])

    featured_image = FileField('Featured Image', validators=[Optional()])
    estimated_hours = IntegerField('Estimated Hours', validators=[Optional()])
    team_size = IntegerField('Team Size', validators=[Optional()])
    difficulty = SelectField('Difficulty', choices=[
        ('', 'Select Difficulty'),
        ('Easy', 'Easy'),
        ('Medium', 'Medium'),
        ('Hard', 'Hard')
    ], validators=[Optional()])

    skill_ids = SelectMultipleField('Skills', choices=[], coerce=int)
    tag_ids = SelectMultipleField('Tags', choices=[], coerce=int)


class ProjectImageForm(FlaskForm):
    image = FileField('Image', validators=[DataRequired()])
    alt_text = StringField('Alt Text', validators=[Optional()])
    caption = StringField('Caption', validators=[Optional()])
    is_thumbnail = BooleanField('Set as Thumbnail')
    display_order = IntegerField('Display Order', default=0)