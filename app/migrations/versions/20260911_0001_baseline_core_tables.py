"""baseline core portfolio tables

Revision ID: 20260911_0001
Revises:
Create Date: 2026-09-11 11:15:00.000000

"""
from alembic import op
import sqlalchemy as sa


revision = '20260911_0001'
down_revision = None
branch_labels = None
depends_on = None


def upgrade():
    op.create_table(
        'users',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('username', sa.String(length=50), nullable=False),
        sa.Column('email', sa.String(length=120), nullable=False),
        sa.Column('password_hash', sa.String(length=255), nullable=False),
        sa.Column('is_admin', sa.Boolean(), nullable=False),
        sa.Column('is_active', sa.Boolean(), nullable=False),
        sa.Column('last_login', sa.DateTime(), nullable=True),
        sa.Column('created_at', sa.DateTime(), nullable=False),
        sa.Column('updated_at', sa.DateTime(), nullable=False),
        sa.PrimaryKeyConstraint('id', name=op.f('pk_users')),
        sa.UniqueConstraint('email', name='uq_users_email'),
        sa.UniqueConstraint('username', name='uq_users_username'),
    )
    with op.batch_alter_table('users', schema=None) as batch_op:
        batch_op.create_index('idx_users_created_at', ['created_at'], unique=False)
        batch_op.create_index('idx_users_email', ['email'], unique=False)
        batch_op.create_index('idx_users_is_active', ['is_active'], unique=False)
        batch_op.create_index('idx_users_is_admin', ['is_admin'], unique=False)
        batch_op.create_index('idx_users_username', ['username'], unique=False)

    op.create_table(
        'profiles',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('full_name', sa.String(length=100), nullable=False),
        sa.Column('headline', sa.String(length=150), nullable=False),
        sa.Column('bio', sa.Text(), nullable=False),
        sa.Column('email', sa.String(length=120), nullable=False),
        sa.Column('phone', sa.String(length=20), nullable=True),
        sa.Column('location', sa.String(length=100), nullable=True),
        sa.Column('avatar_url', sa.String(length=500), nullable=True),
        sa.Column('resume_url', sa.String(length=500), nullable=True),
        sa.Column('github_url', sa.String(length=500), nullable=True),
        sa.Column('linkedin_url', sa.String(length=500), nullable=True),
        sa.Column('twitter_url', sa.String(length=500), nullable=True),
        sa.Column('facebook_url', sa.String(length=500), nullable=True),
        sa.Column('whatsapp_url', sa.String(length=500), nullable=True),
        sa.Column('instagram_url', sa.String(length=500), nullable=True),
        sa.Column('youtube_url', sa.String(length=500), nullable=True),
        sa.Column('website_url', sa.String(length=500), nullable=True),
        sa.Column('created_at', sa.DateTime(), nullable=False),
        sa.Column('updated_at', sa.DateTime(), nullable=False),
        sa.PrimaryKeyConstraint('id', name=op.f('pk_profiles')),
        sa.UniqueConstraint('email', name='uq_profiles_email'),
    )
    with op.batch_alter_table('profiles', schema=None) as batch_op:
        batch_op.create_index('idx_profiles_email', ['email'], unique=False)
        batch_op.create_index('idx_profiles_full_name', ['full_name'], unique=False)
        batch_op.create_index('idx_profiles_updated_at', ['updated_at'], unique=False)

    op.create_table(
        'skills',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('name', sa.String(length=50), nullable=False),
        sa.Column('category', sa.String(length=50), nullable=False),
        sa.Column('proficiency_percentage', sa.Integer(), nullable=True),
        sa.Column('icon_class', sa.String(length=100), nullable=True),
        sa.Column('icon_svg', sa.Text(), nullable=True),
        sa.Column('description', sa.String(length=255), nullable=True),
        sa.Column('display_order', sa.Integer(), nullable=True),
        sa.Column('is_featured', sa.Boolean(), nullable=False),
        sa.Column('years_experience', sa.Integer(), nullable=True),
        sa.Column('created_at', sa.DateTime(), nullable=False),
        sa.Column('updated_at', sa.DateTime(), nullable=False),
        sa.CheckConstraint('proficiency_percentage >= 0 AND proficiency_percentage <= 100', name=op.f('ck_skills_ck_skills_proficiency_range')),
        sa.PrimaryKeyConstraint('id', name=op.f('pk_skills')),
        sa.UniqueConstraint('name', name='uq_skills_name'),
    )
    with op.batch_alter_table('skills', schema=None) as batch_op:
        batch_op.create_index('idx_skills_category', ['category'], unique=False)
        batch_op.create_index('idx_skills_display_order', ['display_order'], unique=False)
        batch_op.create_index('idx_skills_is_featured', ['is_featured'], unique=False)
        batch_op.create_index('idx_skills_name', ['name'], unique=False)
        batch_op.create_index('idx_skills_proficiency', ['proficiency_percentage'], unique=False)

    op.create_table(
        'tags',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('name', sa.String(length=50), nullable=False),
        sa.Column('slug', sa.String(length=50), nullable=False),
        sa.Column('color', sa.String(length=7), nullable=True),
        sa.Column('created_at', sa.DateTime(), nullable=False),
        sa.Column('updated_at', sa.DateTime(), nullable=False),
        sa.PrimaryKeyConstraint('id', name=op.f('pk_tags')),
        sa.UniqueConstraint('name', name='uq_tags_name'),
        sa.UniqueConstraint('slug', name='uq_tags_slug'),
    )
    with op.batch_alter_table('tags', schema=None) as batch_op:
        batch_op.create_index('idx_tags_name', ['name'], unique=False)
        batch_op.create_index('idx_tags_slug', ['slug'], unique=False)

    op.create_table(
        'projects',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('title', sa.String(length=150), nullable=False),
        sa.Column('slug', sa.String(length=150), nullable=False),
        sa.Column('summary', sa.String(length=255), nullable=False),
        sa.Column('description', sa.Text(), nullable=False),
        sa.Column('featured_image_url', sa.String(length=500), nullable=True),
        sa.Column('featured_image_alt', sa.String(length=150), nullable=True),
        sa.Column('video_url', sa.String(length=500), nullable=True),
        sa.Column('live_demo_url', sa.String(length=500), nullable=True),
        sa.Column('github_url', sa.String(length=500), nullable=True),
        sa.Column('documentation_url', sa.String(length=500), nullable=True),
        sa.Column('is_featured', sa.Boolean(), nullable=False),
        sa.Column('display_order', sa.Integer(), nullable=True),
        sa.Column('status', sa.String(length=20), nullable=False),
        sa.Column('completion_date', sa.Date(), nullable=True),
        sa.Column('estimated_hours', sa.Integer(), nullable=True),
        sa.Column('team_size', sa.Integer(), nullable=True),
        sa.Column('difficulty', sa.String(length=20), nullable=True),
        sa.Column('created_at', sa.DateTime(), nullable=False),
        sa.Column('updated_at', sa.DateTime(), nullable=False),
        sa.CheckConstraint("status IN ('draft', 'published', 'archived')", name=op.f('ck_projects_ck_projects_status')),
        sa.PrimaryKeyConstraint('id', name=op.f('pk_projects')),
        sa.UniqueConstraint('slug', name='uq_projects_slug'),
    )
    with op.batch_alter_table('projects', schema=None) as batch_op:
        batch_op.create_index('idx_projects_created_at', ['created_at'], unique=False)
        batch_op.create_index('idx_projects_display_order', ['display_order'], unique=False)
        batch_op.create_index('idx_projects_is_featured', ['is_featured'], unique=False)
        batch_op.create_index('idx_projects_slug', ['slug'], unique=False)
        batch_op.create_index('idx_projects_status', ['status'], unique=False)
        batch_op.create_index('idx_projects_status_featured', ['status', 'is_featured'], unique=False)

    op.create_table(
        'education',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('institution', sa.String(length=150), nullable=False),
        sa.Column('institution_logo_url', sa.String(length=500), nullable=True),
        sa.Column('institution_website', sa.String(length=500), nullable=True),
        sa.Column('degree', sa.String(length=100), nullable=False),
        sa.Column('degree_level', sa.String(length=20), nullable=True),
        sa.Column('field_of_study', sa.String(length=100), nullable=True),
        sa.Column('start_date', sa.Date(), nullable=False),
        sa.Column('end_date', sa.Date(), nullable=True),
        sa.Column('is_current', sa.Boolean(), nullable=False),
        sa.Column('grade', sa.String(length=20), nullable=True),
        sa.Column('grade_scale', sa.String(length=10), nullable=True),
        sa.Column('description', sa.Text(), nullable=True),
        sa.Column('achievements', sa.Text(), nullable=True),
        sa.Column('display_order', sa.Integer(), nullable=True),
        sa.Column('created_at', sa.DateTime(), nullable=False),
        sa.Column('updated_at', sa.DateTime(), nullable=False),
        sa.CheckConstraint("degree_level IN ('certificate', 'associate', 'bachelor', 'master', 'doctorate', 'other')", name=op.f('ck_education_ck_education_degree_level')),
        sa.CheckConstraint('start_date <= COALESCE(end_date, CURRENT_DATE)', name=op.f('ck_education_ck_education_date_valid')),
        sa.PrimaryKeyConstraint('id', name=op.f('pk_education')),
    )
    with op.batch_alter_table('education', schema=None) as batch_op:
        batch_op.create_index('idx_education_created_at', ['created_at'], unique=False)
        batch_op.create_index('idx_education_display_order', ['display_order'], unique=False)
        batch_op.create_index('idx_education_institution', ['institution'], unique=False)
        batch_op.create_index('idx_education_start_date', ['start_date'], unique=False)

    op.create_table(
        'experiences',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('company', sa.String(length=100), nullable=False),
        sa.Column('company_logo_url', sa.String(length=500), nullable=True),
        sa.Column('company_website', sa.String(length=500), nullable=True),
        sa.Column('role', sa.String(length=100), nullable=False),
        sa.Column('location', sa.String(length=100), nullable=True),
        sa.Column('employment_type', sa.String(length=20), nullable=False),
        sa.Column('start_date', sa.Date(), nullable=False),
        sa.Column('end_date', sa.Date(), nullable=True),
        sa.Column('is_current', sa.Boolean(), nullable=False),
        sa.Column('description', sa.Text(), nullable=False),
        sa.Column('achievements', sa.Text(), nullable=True),
        sa.Column('technologies', sa.Text(), nullable=True),
        sa.Column('display_order', sa.Integer(), nullable=True),
        sa.Column('created_at', sa.DateTime(), nullable=False),
        sa.Column('updated_at', sa.DateTime(), nullable=False),
        sa.CheckConstraint("employment_type IN ('full-time', 'part-time', 'contract', 'internship', 'freelance')", name=op.f('ck_experiences_ck_experiences_employment_type')),
        sa.CheckConstraint('start_date <= COALESCE(end_date, CURRENT_DATE)', name=op.f('ck_experiences_ck_experiences_date_valid')),
        sa.PrimaryKeyConstraint('id', name=op.f('pk_experiences')),
    )
    with op.batch_alter_table('experiences', schema=None) as batch_op:
        batch_op.create_index('idx_experiences_company', ['company'], unique=False)
        batch_op.create_index('idx_experiences_created_at', ['created_at'], unique=False)
        batch_op.create_index('idx_experiences_current_company', ['is_current', 'company'], unique=False)
        batch_op.create_index('idx_experiences_display_order', ['display_order'], unique=False)
        batch_op.create_index('idx_experiences_is_current', ['is_current'], unique=False)
        batch_op.create_index('idx_experiences_start_date', ['start_date'], unique=False)

    op.create_table(
        'certifications',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('name', sa.String(length=150), nullable=False),
        sa.Column('issuer', sa.String(length=150), nullable=False),
        sa.Column('credential_id', sa.String(length=100), nullable=True),
        sa.Column('credential_url', sa.String(length=500), nullable=True),
        sa.Column('logo_url', sa.String(length=500), nullable=True),
        sa.Column('issue_date', sa.Date(), nullable=False),
        sa.Column('expiry_date', sa.Date(), nullable=True),
        sa.Column('is_lifetime', sa.Boolean(), nullable=False),
        sa.Column('description', sa.Text(), nullable=True),
        sa.Column('skills_acquired', sa.Text(), nullable=True),
        sa.Column('is_active', sa.Boolean(), nullable=False),
        sa.Column('is_verified', sa.Boolean(), nullable=False),
        sa.Column('verified_at', sa.DateTime(), nullable=True),
        sa.Column('display_order', sa.Integer(), nullable=True),
        sa.Column('created_at', sa.DateTime(), nullable=False),
        sa.Column('updated_at', sa.DateTime(), nullable=False),
        sa.CheckConstraint('expiry_date IS NULL OR expiry_date >= issue_date', name=op.f('ck_certifications_ck_certification_expiry_valid')),
        sa.PrimaryKeyConstraint('id', name=op.f('pk_certifications')),
        sa.UniqueConstraint('credential_id', 'issuer', name='uq_certification_credential'),
    )
    with op.batch_alter_table('certifications', schema=None) as batch_op:
        batch_op.create_index('idx_certifications_display_order', ['display_order'], unique=False)
        batch_op.create_index('idx_certifications_expiry_date', ['expiry_date'], unique=False)
        batch_op.create_index('idx_certifications_is_active', ['is_active'], unique=False)
        batch_op.create_index('idx_certifications_is_verified', ['is_verified'], unique=False)
        batch_op.create_index('idx_certifications_issue_date', ['issue_date'], unique=False)
        batch_op.create_index('idx_certifications_issuer', ['issuer'], unique=False)
        batch_op.create_index('idx_certifications_name', ['name'], unique=False)
        batch_op.create_index('idx_certifications_name_issuer', ['name', 'issuer'], unique=False)

    op.create_table(
        'contact_messages',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('sender_name', sa.String(length=100), nullable=False),
        sa.Column('sender_email', sa.String(length=120), nullable=False),
        sa.Column('subject', sa.String(length=200), nullable=False),
        sa.Column('message', sa.Text(), nullable=False),
        sa.Column('is_read', sa.Boolean(), nullable=False),
        sa.Column('is_spam', sa.Boolean(), nullable=False),
        sa.Column('ip_address', sa.String(length=45), nullable=True),
        sa.Column('user_agent', sa.String(length=255), nullable=True),
        sa.Column('referrer', sa.String(length=500), nullable=True),
        sa.Column('created_at', sa.DateTime(), nullable=False),
        sa.Column('updated_at', sa.DateTime(), nullable=False),
        sa.CheckConstraint('LENGTH(message) >= 10', name=op.f('ck_contact_messages_ck_contact_message_min_length')),
        sa.CheckConstraint('LENGTH(subject) >= 3', name=op.f('ck_contact_messages_ck_contact_subject_min_length')),
        sa.PrimaryKeyConstraint('id', name=op.f('pk_contact_messages')),
    )
    with op.batch_alter_table('contact_messages', schema=None) as batch_op:
        batch_op.create_index('idx_contact_created_at', ['created_at'], unique=False)
        batch_op.create_index('idx_contact_created_read', ['created_at', 'is_read'], unique=False)
        batch_op.create_index('idx_contact_email_read', ['sender_email', 'is_read'], unique=False)
        batch_op.create_index('idx_contact_is_read', ['is_read'], unique=False)
        batch_op.create_index('idx_contact_is_spam', ['is_spam'], unique=False)
        batch_op.create_index('idx_contact_sender_email', ['sender_email'], unique=False)

    op.create_table(
        'site_settings',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('key', sa.String(length=100), nullable=False),
        sa.Column('value', sa.Text(), nullable=False),
        sa.Column('value_type', sa.String(length=20), nullable=False),
        sa.Column('category', sa.String(length=50), nullable=True),
        sa.Column('description', sa.String(length=255), nullable=True),
        sa.Column('is_public', sa.Boolean(), nullable=False),
        sa.Column('created_at', sa.DateTime(), nullable=False),
        sa.Column('updated_at', sa.DateTime(), nullable=False),
        sa.PrimaryKeyConstraint('id', name=op.f('pk_site_settings')),
        sa.UniqueConstraint('key', name='uq_settings_key'),
    )
    with op.batch_alter_table('site_settings', schema=None) as batch_op:
        batch_op.create_index('idx_settings_category', ['category'], unique=False)
        batch_op.create_index('idx_settings_key', ['key'], unique=False)

    op.create_table(
        'project_images',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('project_id', sa.Integer(), nullable=False),
        sa.Column('image_url', sa.String(length=500), nullable=False),
        sa.Column('alt_text', sa.String(length=150), nullable=True),
        sa.Column('caption', sa.String(length=200), nullable=True),
        sa.Column('display_order', sa.Integer(), nullable=True),
        sa.Column('is_thumbnail', sa.Boolean(), nullable=True),
        sa.Column('created_at', sa.DateTime(), nullable=False),
        sa.Column('updated_at', sa.DateTime(), nullable=False),
        sa.ForeignKeyConstraint(['project_id'], ['projects.id'], name=op.f('fk_project_images_project_id_projects'), ondelete='CASCADE'),
        sa.PrimaryKeyConstraint('id', name=op.f('pk_project_images')),
    )
    with op.batch_alter_table('project_images', schema=None) as batch_op:
        batch_op.create_index('idx_project_images_created_at', ['created_at'], unique=False)
        batch_op.create_index('idx_project_images_display_order', ['display_order'], unique=False)
        batch_op.create_index('idx_project_images_is_thumbnail', ['is_thumbnail'], unique=False)
        batch_op.create_index('idx_project_images_project', ['project_id'], unique=False)
        batch_op.create_index('idx_project_images_project_order', ['project_id', 'display_order'], unique=False)

    op.create_table(
        'project_skills',
        sa.Column('project_id', sa.Integer(), nullable=False),
        sa.Column('skill_id', sa.Integer(), nullable=False),
        sa.Column('created_at', sa.DateTime(), nullable=True),
        sa.ForeignKeyConstraint(['project_id'], ['projects.id'], ondelete='CASCADE'),
        sa.ForeignKeyConstraint(['skill_id'], ['skills.id'], ondelete='CASCADE'),
        sa.PrimaryKeyConstraint('project_id', 'skill_id'),
    )
    with op.batch_alter_table('project_skills', schema=None) as batch_op:
        batch_op.create_index('idx_project_skills_project', ['project_id'], unique=False)
        batch_op.create_index('idx_project_skills_skill', ['skill_id'], unique=False)

    op.create_table(
        'project_tags',
        sa.Column('project_id', sa.Integer(), nullable=False),
        sa.Column('tag_id', sa.Integer(), nullable=False),
        sa.Column('created_at', sa.DateTime(), nullable=True),
        sa.ForeignKeyConstraint(['project_id'], ['projects.id'], ondelete='CASCADE'),
        sa.ForeignKeyConstraint(['tag_id'], ['tags.id'], ondelete='CASCADE'),
        sa.PrimaryKeyConstraint('project_id', 'tag_id'),
    )
    with op.batch_alter_table('project_tags', schema=None) as batch_op:
        batch_op.create_index('idx_project_tags_project', ['project_id'], unique=False)
        batch_op.create_index('idx_project_tags_tag', ['tag_id'], unique=False)


def downgrade():
    with op.batch_alter_table('project_tags', schema=None) as batch_op:
        batch_op.drop_index('idx_project_tags_tag')
        batch_op.drop_index('idx_project_tags_project')
    op.drop_table('project_tags')

    with op.batch_alter_table('project_skills', schema=None) as batch_op:
        batch_op.drop_index('idx_project_skills_skill')
        batch_op.drop_index('idx_project_skills_project')
    op.drop_table('project_skills')

    with op.batch_alter_table('project_images', schema=None) as batch_op:
        batch_op.drop_index('idx_project_images_project_order')
        batch_op.drop_index('idx_project_images_project')
        batch_op.drop_index('idx_project_images_is_thumbnail')
        batch_op.drop_index('idx_project_images_display_order')
        batch_op.drop_index('idx_project_images_created_at')
    op.drop_table('project_images')

    with op.batch_alter_table('site_settings', schema=None) as batch_op:
        batch_op.drop_index('idx_settings_key')
        batch_op.drop_index('idx_settings_category')
    op.drop_table('site_settings')

    with op.batch_alter_table('contact_messages', schema=None) as batch_op:
        batch_op.drop_index('idx_contact_sender_email')
        batch_op.drop_index('idx_contact_is_spam')
        batch_op.drop_index('idx_contact_is_read')
        batch_op.drop_index('idx_contact_email_read')
        batch_op.drop_index('idx_contact_created_read')
        batch_op.drop_index('idx_contact_created_at')
    op.drop_table('contact_messages')

    with op.batch_alter_table('certifications', schema=None) as batch_op:
        batch_op.drop_index('idx_certifications_name_issuer')
        batch_op.drop_index('idx_certifications_name')
        batch_op.drop_index('idx_certifications_issuer')
        batch_op.drop_index('idx_certifications_issue_date')
        batch_op.drop_index('idx_certifications_is_verified')
        batch_op.drop_index('idx_certifications_is_active')
        batch_op.drop_index('idx_certifications_expiry_date')
        batch_op.drop_index('idx_certifications_display_order')
    op.drop_table('certifications')

    with op.batch_alter_table('experiences', schema=None) as batch_op:
        batch_op.drop_index('idx_experiences_start_date')
        batch_op.drop_index('idx_experiences_is_current')
        batch_op.drop_index('idx_experiences_display_order')
        batch_op.drop_index('idx_experiences_current_company')
        batch_op.drop_index('idx_experiences_created_at')
        batch_op.drop_index('idx_experiences_company')
    op.drop_table('experiences')

    with op.batch_alter_table('education', schema=None) as batch_op:
        batch_op.drop_index('idx_education_start_date')
        batch_op.drop_index('idx_education_institution')
        batch_op.drop_index('idx_education_display_order')
        batch_op.drop_index('idx_education_created_at')
    op.drop_table('education')

    with op.batch_alter_table('projects', schema=None) as batch_op:
        batch_op.drop_index('idx_projects_status_featured')
        batch_op.drop_index('idx_projects_status')
        batch_op.drop_index('idx_projects_slug')
        batch_op.drop_index('idx_projects_is_featured')
        batch_op.drop_index('idx_projects_display_order')
        batch_op.drop_index('idx_projects_created_at')
    op.drop_table('projects')

    with op.batch_alter_table('tags', schema=None) as batch_op:
        batch_op.drop_index('idx_tags_slug')
        batch_op.drop_index('idx_tags_name')
    op.drop_table('tags')

    with op.batch_alter_table('skills', schema=None) as batch_op:
        batch_op.drop_index('idx_skills_proficiency')
        batch_op.drop_index('idx_skills_name')
        batch_op.drop_index('idx_skills_is_featured')
        batch_op.drop_index('idx_skills_display_order')
        batch_op.drop_index('idx_skills_category')
    op.drop_table('skills')

    with op.batch_alter_table('profiles', schema=None) as batch_op:
        batch_op.drop_index('idx_profiles_updated_at')
        batch_op.drop_index('idx_profiles_full_name')
        batch_op.drop_index('idx_profiles_email')
    op.drop_table('profiles')

    with op.batch_alter_table('users', schema=None) as batch_op:
        batch_op.drop_index('idx_users_username')
        batch_op.drop_index('idx_users_is_admin')
        batch_op.drop_index('idx_users_is_active')
        batch_op.drop_index('idx_users_email')
        batch_op.drop_index('idx_users_created_at')
    op.drop_table('users')
