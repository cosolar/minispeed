import os
import tempfile

_TMP = tempfile.mkdtemp(prefix="minispeed-test-")
os.environ["MINISPEED_DATA_DIR"] = _TMP
os.environ["MINISPEED_DATABASE_URL"] = f"sqlite:///{_TMP}/test.db"
os.environ["MINISPEED_SECRET_KEY"] = "unit-test-secret-key"
os.environ["MINISPEED_ADMIN_PASSWORD"] = "TestPass123!"
os.environ["MINISPEED_CHUNK_MB"] = "1"
os.environ["MINISPEED_MAX_UPLOAD_MB"] = "32"
