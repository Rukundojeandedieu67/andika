"""Create or promote the configured bootstrap administrator."""

from __future__ import annotations

import logging

from app.core.config import get_settings
from app.database.session import get_session_factory
from app.services.bootstrap_service import ensure_super_admin


def main() -> None:
    """Run the bootstrap operation from the configured environment."""

    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(message)s")
    settings = get_settings()
    with get_session_factory()() as session:
        ensure_super_admin(session, settings)
        session.commit()


if __name__ == "__main__":
    main()
