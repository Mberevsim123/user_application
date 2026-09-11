"""add blog tags table

Revision ID: 9b6d4e2f1a30
Revises: 6551fce3e9e6
Create Date: 2026-09-05 15:31:00.000000

"""
from alembic import op
import sqlalchemy as sa


revision = '9b6d4e2f1a30'
down_revision = '6551fce3e9e6'
branch_labels = None
depends_on = None


def upgrade():
    bind = op.get_bind()
    inspector = sa.inspect(bind)
    if 'blog_tags' in inspector.get_table_names():
        return

    op.create_table(
        'blog_tags',
        sa.Column('blog_post_id', sa.Integer(), nullable=False),
        sa.Column('tag_id', sa.Integer(), nullable=False),
        sa.ForeignKeyConstraint(['blog_post_id'], ['blog_posts.id'], ondelete='CASCADE'),
        sa.ForeignKeyConstraint(['tag_id'], ['tags.id'], ondelete='CASCADE'),
        sa.PrimaryKeyConstraint('blog_post_id', 'tag_id'),
    )
    with op.batch_alter_table('blog_tags', schema=None) as batch_op:
        batch_op.create_index('idx_blog_tags_blog_post', ['blog_post_id'], unique=False)
        batch_op.create_index('idx_blog_tags_tag', ['tag_id'], unique=False)


def downgrade():
    bind = op.get_bind()
    inspector = sa.inspect(bind)
    if 'blog_tags' not in inspector.get_table_names():
        return

    with op.batch_alter_table('blog_tags', schema=None) as batch_op:
        batch_op.drop_index('idx_blog_tags_tag')
        batch_op.drop_index('idx_blog_tags_blog_post')
    op.drop_table('blog_tags')
