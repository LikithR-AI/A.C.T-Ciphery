from scripts.datasets.download_datasets import download


def test_gated_dataset_does_not_claim_download():
    assert download("faceforensics-plus-plus") == 2
