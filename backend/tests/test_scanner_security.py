import pytest

import scanner


@pytest.mark.parametrize("url", ["http://127.0.0.1", "http://localhost", "http://169.254.169.254/latest/meta-data"])
def test_scanner_blocks_local_and_metadata_targets(url):
    with pytest.raises(ValueError):
        scanner._validate_target_url(url)
