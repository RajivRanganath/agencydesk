"""Add the client review status, project colors and demo sandboxes

Revision ID: 7a90c4e1d6f2
Revises: 3c1d7a52e9b4

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = '7a90c4e1d6f2'
down_revision: Union[str, Sequence[str], None] = '3c1d7a52e9b4'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    if op.get_bind().dialect.name == 'postgresql':
        op.execute("ALTER TYPE taskstatusenum ADD VALUE IF NOT EXISTS 'client_review' BEFORE 'done'")
    op.add_column('projects', sa.Column('color', sa.String(), nullable=True))
    op.create_table(
        'demo_sandboxes',
        sa.Column('id', sa.String(), primary_key=True),
        sa.Column('created_at', sa.DateTime(), nullable=False),
        sa.Column('data_json', sa.String(), nullable=False),
    )


def downgrade() -> None:
    op.drop_table('demo_sandboxes')
    op.drop_column('projects', 'color')
    op.execute("UPDATE tasks SET status = 'in_progress' WHERE status = 'client_review'")
    if op.get_bind().dialect.name == 'postgresql':
        # PostgreSQL cannot remove one value from a type, so the type is made again without it
        op.execute("ALTER TYPE taskstatusenum RENAME TO taskstatusenum_old")
        op.execute("CREATE TYPE taskstatusenum AS ENUM ('todo', 'in_progress', 'done')")
        op.execute("ALTER TABLE tasks ALTER COLUMN status TYPE taskstatusenum USING status::text::taskstatusenum")
        op.execute("DROP TYPE taskstatusenum_old")
