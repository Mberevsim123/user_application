from flask_wtf import FlaskForm
from wtforms import StringField, TextAreaField, FileField
from wtforms.validators import DataRequired, Email, Optional, URL, Length, Regexp

class ProfileForm(FlaskForm):
    full_name = StringField('Full Name', validators=[
        DataRequired(message='Full name is required'),
        Length(min=2, max=100, message='Name must be between 2 and 100 characters')
    ])
    headline = StringField('Headline', validators=[
        DataRequired(message='Headline is required'),
        Length(max=150, message='Headline must be less than 150 characters')
    ])
    bio = TextAreaField('Bio', validators=[
        DataRequired(message='Bio is required')
    ])
    email = StringField('Email', validators=[
        DataRequired(message='Email is required'),
        Email(message='Please enter a valid email address')
    ])
    phone = StringField('Phone', validators=[
        Optional(),
        Regexp(r'^\+?[\d\s-]{10,20}$', message='Please enter a valid phone number')
    ])
    location = StringField('Location', validators=[Optional()])
    avatar_url = FileField('Profile Image', validators=[Optional()])
    resume_url = FileField('Resume', validators=[Optional()])

class SocialLinksForm(FlaskForm):
    github_url = StringField('GitHub', validators=[Optional(), URL(message='Please enter a valid URL')])
    linkedin_url = StringField('LinkedIn', validators=[Optional(), URL(message='Please enter a valid URL')])
    twitter_url = StringField('Twitter', validators=[Optional(), URL(message='Please enter a valid URL')])
    facebook_url = StringField('Facebook', validators=[Optional(), URL(message='Please enter a valid URL')])
    whatsapp_url = StringField('WhatsApp', validators=[Optional(), URL(message='Please enter a valid URL')])
    instagram_url = StringField('Instagram', validators=[Optional(), URL(message='Please enter a valid URL')])
    youtube_url = StringField('YouTube', validators=[Optional(), URL(message='Please enter a valid URL')])
    website_url = StringField('Website', validators=[Optional(), URL(message='Please enter a valid URL')])