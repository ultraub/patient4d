"""Source images through WintEHR's /api/dicom proxy, against a fake WintEHR backend (no network)."""

from __future__ import annotations

import httpx
import pytest
from fastapi.testclient import TestClient

from p4d import contracts
from p4d.app import create_app
from p4d.ehr import WintEHRImageArchive
from p4d.errors import P4DError

STUDY = "1.2.3.4"
PNG = b"\x89PNG\r\n\x1a\nfake"

METADATA = {
    "studyInstanceUID": STUDY,
    "instances": [
        # Archive order is not instance order.
        {"seriesInstanceUID": "1.2.3.4.2", "sopInstanceUID": "1.2.3.4.2.3", "instanceNumber": "3", "modality": "CT", "numberOfFrames": 1},
        {"seriesInstanceUID": "1.2.3.4.1", "sopInstanceUID": "1.2.3.4.1.1", "instanceNumber": "1", "modality": "CT", "numberOfFrames": 1},
        {"seriesInstanceUID": "1.2.3.4.2", "sopInstanceUID": "1.2.3.4.2.1", "instanceNumber": "1", "modality": "CT", "numberOfFrames": None},
        {"seriesInstanceUID": "1.2.3.4.2", "sopInstanceUID": "1.2.3.4.2.2", "instanceNumber": "2", "modality": "CT", "numberOfFrames": 1},
    ],
}

seen: list[httpx.Request] = []


def fake_wintehr(request: httpx.Request) -> httpx.Response:
    seen.append(request)
    path = request.url.path
    if path == f"/api/dicom/studies/{STUDY}/metadata":
        return httpx.Response(200, json=METADATA)
    if path.startswith(f"/api/dicom/studies/{STUDY}/series/") and path.endswith("/image"):
        return httpx.Response(200, content=PNG, headers={"content-type": "image/png"})
    if path == "/api/dicom/studies/9.9/metadata":
        return httpx.Response(503, json={"detail": "DICOM server not configured"})
    return httpx.Response(404, json={"detail": "Not found"})


@pytest.fixture
def archive():
    seen.clear()
    return WintEHRImageArchive("http://wintehr.test/", transport=httpx.MockTransport(fake_wintehr))


async def test_image_set_groups_by_series_in_instance_order(archive):
    result = await archive.image_set(f"urn:oid:{STUDY}")
    contracts.validate("DicomImageSet", result)
    assert result["studyInstanceUid"] == STUDY
    assert [s["seriesInstanceUid"] for s in result["series"]] == ["1.2.3.4.2", "1.2.3.4.1"]
    assert [i["instanceNumber"] for i in result["series"][0]["instances"]] == [1, 2, 3]
    assert result["series"][0]["instances"][0]["numberOfFrames"] == 1
    assert seen[0].url.params["images_only"] == "true"


async def test_image_passes_frame_and_window(archive):
    content, media_type = await archive.image(STUDY, "1.2.3.4.2", "1.2.3.4.2.1", frame=2, window_center=-600, window_width=1500)
    assert (content, media_type) == (PNG, "image/png")
    assert dict(seen[0].url.params) == {"frame": "2", "window_center": "-600", "window_width": "1500"}


async def test_errors_map_to_api_error_codes(archive):
    with pytest.raises(P4DError) as missing:
        await archive.image_set("5.6.7")
    assert missing.value.code == "study_not_found"
    with pytest.raises(P4DError) as down:
        await archive.image_set("9.9")
    assert down.value.code == "ehr_unavailable" and "not configured" in down.value.message


@pytest.mark.parametrize("uid", ["../fhir", "1.2.3/../../x", "1..2", "abc", "1" * 65, ""])
async def test_malformed_uids_never_reach_a_url(archive, uid):
    with pytest.raises(P4DError) as bad:
        await archive.image(STUDY, uid, "1.2")
    assert bad.value.code == "invalid_request"
    assert not seen


def test_routes_serve_the_image_set_and_frames(archive):
    client = TestClient(create_app(image_archive=archive))
    body = client.get(f"/api/dicom/studies/{STUDY}").json()
    assert len(body["series"]) == 2
    image = client.get(f"/api/dicom/studies/{STUDY}/series/1.2.3.4.2/instances/1.2.3.4.2.1/image?frame=1&windowCenter=40&windowWidth=400")
    assert image.status_code == 200 and image.content == PNG
    assert image.headers["content-type"] == "image/png"
    assert client.get(f"/api/dicom/studies/{STUDY}/series/x/instances/1.2/image").json()["error"]["code"] == "invalid_request"


def test_routes_say_when_no_archive_is_connected(client):
    response = client.get(f"/api/dicom/studies/{STUDY}")
    assert response.status_code == 502
    assert response.json()["error"]["code"] == "ehr_unavailable"


# ---- Series labels from the ImagingStudy ----------------------------------------

from p4d.ehr.wintehr_images import annotate_image_set  # noqa: E402

EXT = "http://patient4d.example.org/fhir/StructureDefinition"


def imaging_study():
    def series(uid, number, description, layer, default, calibrated):
        return {"uid": uid, "number": number, "description": description, "extension": [
            {"url": f"{EXT}/display-layer", "valueCode": layer},
            {"url": f"{EXT}/display-default", "valueBoolean": default},
            {"url": f"{EXT}/measurement-calibrated", "valueBoolean": calibrated},
        ]}
    return {"resourceType": "ImagingStudy", "id": "s", "identifier": [{"value": f"urn:oid:{STUDY}"}], "series": [
        series("1.2.3.4.1", 1, "A4C 2D", "computational", False, True),
        series("urn:oid:1.2.3.4.2", 101, "A4C 2D - AI-GENERATED SYNTHETIC (uncalibrated)", "realism", True, False),
    ]}


async def test_series_are_labelled_from_the_imaging_study_and_the_default_comes_first(archive):
    image_set = annotate_image_set(await archive.image_set(STUDY), imaging_study())
    first, second = image_set["series"]
    assert first["seriesInstanceUid"] == "1.2.3.4.2" and first["layer"] == "realism" and first["displayDefault"] is True
    assert first["measurementCalibrated"] is False and first["seriesNumber"] == 101 and first["description"].startswith("A4C 2D - AI")
    assert second["layer"] == "computational" and second["measurementCalibrated"] is True and second["seriesNumber"] == 1
    contracts.validate("DicomImageSet", image_set)


async def test_series_the_study_does_not_list_are_left_alone(archive):
    image_set = annotate_image_set(await archive.image_set(STUDY), {"series": [{"uid": "9.9", "description": "other"}]})
    assert all("layer" not in s and "description" not in s for s in image_set["series"])
    assert annotate_image_set(await archive.image_set(STUDY), None)["series"]


class StudyLookup:
    """Minimal adapter: only what the image-set route asks for."""

    source = "wintehr"

    async def get_imaging_study_by_uid(self, study_uid):
        return imaging_study() if study_uid == STUDY else None

    async def get_patient(self, patient_id):
        raise P4DError("patient_not_found", "n/a")


def test_route_returns_labelled_series(archive):
    client = TestClient(create_app(image_archive=archive, ehr=StudyLookup()))
    body = client.get(f"/api/dicom/studies/{STUDY}").json()
    assert [s.get("layer") for s in body["series"]] == ["realism", "computational"]
