"""SDD-IT-SET-06 Fixture endpoint -> TestService -> S3-compatible bucket"""

from it_support import count

MB = 1024 * 1024


def test_limits_and_reasons(api, db, storage) -> None:
    tid = api.create_test()["id"]
    for i in range(4):
        assert (
            api.post(f"/tests/{tid}/fixture-files", files={"file": (f"f{i}.pdf", b"x")}).status_code
            == 201
        )

    r = api.post(f"/tests/{tid}/fixture-files", files={"file": ("photo.png", b"x" * 2 * MB)})
    assert r.status_code == 201 and r.json() == {"fileName": "photo.png", "sizeBytes": 2 * MB}

    refused = {
        "setup.exe": (b"MZ", "executable_file"),
        "video.mp4": (b"x" * 11 * MB, "file_too_large"),
        "sixth.pdf": (b"x", "fixture_limit"),
    }
    for name, (content, code) in refused.items():
        r = api.post(f"/tests/{tid}/fixture-files", files={"file": (name, content)})
        assert r.status_code == 422 and r.json()["code"] == code, name
    assert count(db, "SELECT count(*) FROM fixture_file WHERE test_id = :t", t=tid) == 5
    assert len(storage.client.list_objects_v2(Bucket=storage.bucket).get("Contents", [])) == 5
