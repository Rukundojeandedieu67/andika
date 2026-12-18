"""Protect article drafts and related content with PostgreSQL RLS."""

from collections.abc import Sequence

from alembic import op

revision: str = "a8f3c1d9e624"
down_revision: str | None = "d2e7f1a9c403"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


_FUNCTIONS = (
    "andika.can_comment_on_post(uuid)",
    "andika.can_read_post(uuid)",
    "andika.can_manage_post(uuid)",
    "andika.can_contribute_publication(uuid)",
    "andika.can_edit_publication(uuid)",
    "andika.is_public_post(uuid)",
    "andika.current_user_is_moderator()",
    "andika.current_user_is_admin()",
    "andika.current_auth_subject()",
    "andika.current_user_id()",
)


def upgrade() -> None:
    """Install claim helpers and row policies for private article content."""

    op.execute("CREATE SCHEMA IF NOT EXISTS andika")
    op.execute("GRANT USAGE ON SCHEMA andika TO PUBLIC")
    op.execute(
        """
        CREATE OR REPLACE FUNCTION andika.current_user_id()
        RETURNS uuid
        LANGUAGE sql
        STABLE
        PARALLEL SAFE
        AS $$
            SELECT NULLIF(current_setting('andika.user_id', true), '')::uuid
        $$
        """
    )
    op.execute(
        """
        CREATE OR REPLACE FUNCTION andika.current_auth_subject()
        RETURNS uuid
        LANGUAGE sql
        STABLE
        PARALLEL SAFE
        AS $$
            SELECT NULLIF(current_setting('request.jwt.claim.sub', true), '')::uuid
        $$
        """
    )
    op.execute(
        """
        CREATE OR REPLACE FUNCTION andika.current_user_is_admin()
        RETURNS boolean
        LANGUAGE sql
        STABLE
        SECURITY DEFINER
        SET search_path = pg_catalog, public, andika
        AS $$
            SELECT EXISTS (
                SELECT 1
                FROM public.users AS account
                WHERE account.id = andika.current_user_id()
                  AND account.role IN ('administrator', 'super_administrator')
                  AND account.is_active
            )
        $$
        """
    )
    op.execute(
        """
        CREATE OR REPLACE FUNCTION andika.current_user_is_moderator()
        RETURNS boolean
        LANGUAGE sql
        STABLE
        SECURITY DEFINER
        SET search_path = pg_catalog, public, andika
        AS $$
            SELECT EXISTS (
                SELECT 1
                FROM public.users AS account
                WHERE account.id = andika.current_user_id()
                  AND account.role IN (
                      'moderator', 'administrator', 'super_administrator'
                  )
                  AND account.is_active
            )
        $$
        """
    )
    op.execute(
        """
        CREATE OR REPLACE FUNCTION andika.can_edit_publication(target_id uuid)
        RETURNS boolean
        LANGUAGE sql
        STABLE
        SECURITY DEFINER
        SET search_path = pg_catalog, public, andika
        AS $$
            SELECT target_id IS NOT NULL AND EXISTS (
                SELECT 1
                FROM public.publications AS publication
                WHERE publication.id = target_id
                  AND publication.status = 'active'
                  AND publication.deleted_at IS NULL
                  AND (
                      publication.owner_id = andika.current_user_id()
                      OR EXISTS (
                          SELECT 1
                          FROM public.publication_memberships AS membership
                          WHERE membership.publication_id = publication.id
                            AND membership.user_id = andika.current_user_id()
                            AND membership.status = 'active'
                            AND membership.role IN ('owner', 'editor')
                      )
                  )
            )
        $$
        """
    )
    op.execute(
        """
        CREATE OR REPLACE FUNCTION andika.can_contribute_publication(target_id uuid)
        RETURNS boolean
        LANGUAGE sql
        STABLE
        SECURITY DEFINER
        SET search_path = pg_catalog, public, andika
        AS $$
            SELECT target_id IS NOT NULL AND EXISTS (
                SELECT 1
                FROM public.publications AS publication
                WHERE publication.id = target_id
                  AND publication.status = 'active'
                  AND publication.deleted_at IS NULL
                  AND (
                      publication.owner_id = andika.current_user_id()
                      OR EXISTS (
                          SELECT 1
                          FROM public.publication_memberships AS membership
                          WHERE membership.publication_id = publication.id
                            AND membership.user_id = andika.current_user_id()
                            AND membership.status = 'active'
                            AND membership.role IN (
                                'owner', 'editor', 'author', 'contributor'
                            )
                      )
                  )
            )
        $$
        """
    )
    op.execute(
        """
        CREATE OR REPLACE FUNCTION andika.can_manage_post(target_id uuid)
        RETURNS boolean
        LANGUAGE sql
        STABLE
        SECURITY DEFINER
        SET search_path = pg_catalog, public, andika
        AS $$
            SELECT target_id IS NOT NULL AND (
                andika.current_user_is_admin()
                OR EXISTS (
                    SELECT 1
                    FROM public.posts AS article
                    WHERE article.id = target_id
                      AND (
                          article.author_id = andika.current_user_id()
                          OR andika.can_edit_publication(article.publication_id)
                      )
                )
            )
        $$
        """
    )
    op.execute(
        """
        CREATE OR REPLACE FUNCTION andika.is_public_post(target_id uuid)
        RETURNS boolean
        LANGUAGE sql
        STABLE
        SECURITY DEFINER
        SET search_path = pg_catalog, public, andika
        AS $$
            SELECT target_id IS NOT NULL AND EXISTS (
                SELECT 1
                FROM public.posts AS article
                WHERE article.id = target_id
                  AND article.status = 'published'
                  AND article.deleted_at IS NULL
                  AND article.published_at IS NOT NULL
                  AND article.published_at <= statement_timestamp()
                  AND (
                      article.editorial_status IS NULL
                      OR article.editorial_status IN ('approved', 'published')
                  )
                  AND (
                      article.publication_id IS NULL
                      OR EXISTS (
                          SELECT 1
                          FROM public.publications AS publication
                          WHERE publication.id = article.publication_id
                            AND publication.visibility = 'public'
                            AND publication.status = 'active'
                            AND publication.deleted_at IS NULL
                      )
                  )
            )
        $$
        """
    )
    op.execute(
        """
        CREATE OR REPLACE FUNCTION andika.can_read_post(target_id uuid)
        RETURNS boolean
        LANGUAGE sql
        STABLE
        SECURITY DEFINER
        SET search_path = pg_catalog, public, andika
        AS $$
            SELECT andika.is_public_post(target_id)
                OR andika.can_manage_post(target_id)
                OR andika.current_user_is_moderator()
        $$
        """
    )
    op.execute(
        """
        CREATE OR REPLACE FUNCTION andika.can_comment_on_post(target_id uuid)
        RETURNS boolean
        LANGUAGE sql
        STABLE
        SECURITY DEFINER
        SET search_path = pg_catalog, public, andika
        AS $$
            SELECT andika.is_public_post(target_id) AND EXISTS (
                SELECT 1
                FROM public.posts AS article
                WHERE article.id = target_id
                  AND article.allow_comments
            )
        $$
        """
    )

    for table in (
        "posts",
        "post_tags",
        "post_redirects",
        "post_revisions",
        "comments",
    ):
        op.execute(f"ALTER TABLE public.{table} ENABLE ROW LEVEL SECURITY")

    op.execute(
        """
        CREATE POLICY posts_select_visible
        ON public.posts FOR SELECT
        USING (andika.can_read_post(id))
        """
    )
    op.execute(
        """
        CREATE POLICY posts_insert_author
        ON public.posts FOR INSERT
        WITH CHECK (
            andika.current_user_is_admin()
            OR (
                author_id = andika.current_user_id()
                AND (
                    publication_id IS NULL
                    OR andika.can_contribute_publication(publication_id)
                )
            )
        )
        """
    )
    op.execute(
        """
        CREATE POLICY posts_update_authorized
        ON public.posts FOR UPDATE
        USING (
            andika.can_manage_post(id)
            OR andika.current_user_is_moderator()
        )
        WITH CHECK (
            andika.current_user_is_moderator()
            OR author_id = andika.current_user_id()
            OR andika.can_edit_publication(publication_id)
            OR andika.can_manage_post(id)
        )
        """
    )
    op.execute(
        """
        CREATE POLICY posts_delete_authorized
        ON public.posts FOR DELETE
        USING (
            andika.can_manage_post(id)
            OR andika.current_user_is_moderator()
        )
        """
    )

    op.execute(
        """
        CREATE POLICY post_tags_select_visible
        ON public.post_tags FOR SELECT
        USING (andika.can_read_post(post_id))
        """
    )
    op.execute(
        """
        CREATE POLICY post_tags_insert_authorized
        ON public.post_tags FOR INSERT
        WITH CHECK (andika.can_manage_post(post_id))
        """
    )
    op.execute(
        """
        CREATE POLICY post_tags_delete_authorized
        ON public.post_tags FOR DELETE
        USING (andika.can_manage_post(post_id))
        """
    )

    op.execute(
        """
        CREATE POLICY post_redirects_select_visible
        ON public.post_redirects FOR SELECT
        USING (andika.can_read_post(post_id))
        """
    )
    op.execute(
        """
        CREATE POLICY post_redirects_insert_authorized
        ON public.post_redirects FOR INSERT
        WITH CHECK (andika.can_manage_post(post_id))
        """
    )
    op.execute(
        """
        CREATE POLICY post_redirects_delete_authorized
        ON public.post_redirects FOR DELETE
        USING (andika.can_manage_post(post_id))
        """
    )

    op.execute(
        """
        CREATE POLICY post_revisions_select_authorized
        ON public.post_revisions FOR SELECT
        USING (andika.can_manage_post(post_id) OR andika.current_user_is_moderator())
        """
    )
    op.execute(
        """
        CREATE POLICY post_revisions_insert_authorized
        ON public.post_revisions FOR INSERT
        WITH CHECK (
            edited_by = andika.current_user_id()
            AND andika.can_manage_post(post_id)
        )
        """
    )

    op.execute(
        """
        CREATE POLICY comments_select_visible
        ON public.comments FOR SELECT
        USING (
            (
                status = 'approved'
                AND deleted_at IS NULL
                AND andika.is_public_post(post_id)
            )
            OR author_id = andika.current_user_id()
            OR andika.can_manage_post(post_id)
            OR andika.current_user_is_moderator()
        )
        """
    )
    op.execute(
        """
        CREATE POLICY comments_insert_reader
        ON public.comments FOR INSERT
        WITH CHECK (
            author_id = andika.current_user_id()
            AND andika.can_comment_on_post(post_id)
            AND status IN ('approved', 'pending')
        )
        """
    )
    op.execute(
        """
        CREATE POLICY comments_update_owner_or_moderator
        ON public.comments FOR UPDATE
        USING (
            author_id = andika.current_user_id()
            OR andika.can_manage_post(post_id)
            OR andika.current_user_is_moderator()
        )
        WITH CHECK (
            (
                author_id = andika.current_user_id()
                AND andika.can_comment_on_post(post_id)
            )
            OR andika.can_manage_post(post_id)
            OR andika.current_user_is_moderator()
        )
        """
    )
    op.execute(
        """
        CREATE POLICY comments_delete_owner_or_moderator
        ON public.comments FOR DELETE
        USING (
            author_id = andika.current_user_id()
            OR andika.can_manage_post(post_id)
            OR andika.current_user_is_moderator()
        )
        """
    )


def downgrade() -> None:
    """Remove article-content policies and helper functions."""

    for table, policies in (
        (
            "comments",
            (
                "comments_delete_owner_or_moderator",
                "comments_update_owner_or_moderator",
                "comments_insert_reader",
                "comments_select_visible",
            ),
        ),
        (
            "post_revisions",
            (
                "post_revisions_insert_authorized",
                "post_revisions_select_authorized",
            ),
        ),
        (
            "post_redirects",
            (
                "post_redirects_delete_authorized",
                "post_redirects_insert_authorized",
                "post_redirects_select_visible",
            ),
        ),
        (
            "post_tags",
            (
                "post_tags_delete_authorized",
                "post_tags_insert_authorized",
                "post_tags_select_visible",
            ),
        ),
        (
            "posts",
            (
                "posts_delete_authorized",
                "posts_update_authorized",
                "posts_insert_author",
                "posts_select_visible",
            ),
        ),
    ):
        for policy in policies:
            op.execute(f"DROP POLICY IF EXISTS {policy} ON public.{table}")
        op.execute(f"ALTER TABLE public.{table} DISABLE ROW LEVEL SECURITY")

    for function in _FUNCTIONS:
        op.execute(f"DROP FUNCTION IF EXISTS {function}")
