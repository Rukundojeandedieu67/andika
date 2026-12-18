"""Transaction-local PostgreSQL identity claim tests."""

import json
import uuid
from types import SimpleNamespace
from unittest.mock import MagicMock

from sqlalchemy.orm import Session

from app.database.rls import set_rls_identity


def test_rls_claims_keep_supabase_subject_separate_from_profile_id() -> None:
    session = MagicMock(spec=Session)
    session.get_bind.return_value = SimpleNamespace(
        dialect=SimpleNamespace(name="postgresql")
    )
    auth_subject = uuid.uuid4()
    user_id = uuid.uuid4()

    set_rls_identity(session, user_id, auth_subject=auth_subject)

    parameters = session.execute.call_args.args[1]
    assert parameters["subject"] == str(auth_subject)
    assert parameters["user_id"] == str(user_id)
    claims = json.loads(parameters["claims"])
    assert claims == {"role": "authenticated", "sub": str(auth_subject)}


def test_unmapped_supabase_identity_has_no_profile_id_yet() -> None:
    session = MagicMock(spec=Session)
    session.get_bind.return_value = SimpleNamespace(
        dialect=SimpleNamespace(name="postgresql")
    )
    auth_subject = uuid.uuid4()

    set_rls_identity(session, None, auth_subject=auth_subject)

    parameters = session.execute.call_args.args[1]
    assert parameters["subject"] == str(auth_subject)
    assert parameters["user_id"] == ""

