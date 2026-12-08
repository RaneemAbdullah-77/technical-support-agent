"""create document chunks table

Revision ID: f89abb363361
Revises: 99348488f560
"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from pgvector.sqlalchemy import Vector

revision: str = "f89abb363361"
down_revision: Union[str, Sequence[str], None] = "99348488f560"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "document_chunks",
        sa.Column("id", sa.UUID(), nullable=False),
        sa.Column("document_id", sa.UUID(), nullable=False),
        sa.Column("content", sa.Text(), nullable=False),
        sa.Column("chunk_index", sa.Integer(), nullable=False),
        sa.Column("embedding", Vector(384), nullable=True),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.ForeignKeyConstraint(
            ["document_id"],
            ["technical_support.documents.id"],
            name="fk_document_chunks_document_id_documents",
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("id", name="pk_document_chunks"),
        schema="technical_support",
    )

    op.create_index(
        "ix_technical_support_document_chunks_document_id",
        "document_chunks",
        ["document_id"],
        unique=False,
        schema="technical_support",
    )


def downgrade() -> None:
    op.drop_index(
        "ix_technical_support_document_chunks_document_id",
        table_name="document_chunks",
        schema="technical_support",
    )

    op.drop_table(
        "document_chunks",
        schema="technical_support",
    )
