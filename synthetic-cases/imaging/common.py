"""Shared DICOM identity + helpers. dicom_uid() MUST match build.py so FHIR ImagingStudy == DICOM headers."""
import uuid, datetime
import numpy as np
from pydicom.dataset import Dataset, FileMetaDataset
from pydicom.uid import ExplicitVRLittleEndian, PYDICOM_IMPLEMENTATION_UID

NS = uuid.UUID("6f1c5b3e-2d0a-4c55-9a77-5e1f00d4a001")
CASE = "HF001"
PATIENT = dict(PatientName="Delane^Marcus", PatientID="p4d-clin-hf001", PatientBirthDate="19620314", PatientSex="M")


def load_case(argv):
    """Import cases.<name> (argv[1], default hf001) and point CASE/PATIENT at it. Generators read common.CASE after this."""
    import importlib
    global CASE, PATIENT
    m = importlib.import_module(f"cases.{argv[1] if len(argv) > 1 else 'hf001'}")
    P = m.PATIENT
    CASE = m.CASE_ID
    PATIENT = dict(PatientName=f"{P['family']}^{P['given']}", PatientID=m.FHIR_PATIENT_ID,
                   PatientBirthDate=P["birthDate"].replace("-", ""), PatientSex=P["gender"][0].upper())
    return m


def study_of(m, modality):
    return next(s for s in m.IMAGING if s["modality"] == modality)


def dicom_uid(*parts):
    return "2.25." + str(uuid.uuid5(NS, "/".join(parts)).int)


def base_ds(sop_class, sop_uid, study, series_key, series_no, modality, series_desc, instance_no):
    meta = FileMetaDataset()
    meta.MediaStorageSOPClassUID = sop_class
    meta.MediaStorageSOPInstanceUID = sop_uid
    meta.TransferSyntaxUID = ExplicitVRLittleEndian
    meta.ImplementationClassUID = PYDICOM_IMPLEMENTATION_UID
    ds = Dataset(); ds.file_meta = meta
    ds.SOPClassUID = sop_class; ds.SOPInstanceUID = sop_uid
    for k, v in PATIENT.items():
        setattr(ds, k, v)
    t = datetime.datetime.fromisoformat(study["started"].replace("Z", "+00:00"))
    ds.StudyDate = ds.SeriesDate = ds.ContentDate = ds.AcquisitionDate = t.strftime("%Y%m%d")
    ds.StudyTime = ds.SeriesTime = ds.ContentTime = ds.AcquisitionTime = t.strftime("%H%M%S")
    ds.StudyInstanceUID = dicom_uid(CASE, study["study_id"])
    ds.SeriesInstanceUID = dicom_uid(CASE, study["study_id"], series_key)
    ds.StudyID = study["study_id"]; ds.AccessionNumber = study["accession"]
    ds.StudyDescription = study["description"]; ds.SeriesDescription = series_desc
    ds.Modality = modality; ds.SeriesNumber = series_no; ds.InstanceNumber = instance_no
    ds.ReferringPhysicianName = "Synthetic^Clinician"
    ds.Manufacturer = "Patient4D Synthetic"; ds.ManufacturerModelName = "Analytic phantom v1"
    ds.InstitutionName = "Patient4D Synthetic Hospital"
    ds.ImageComments = "SYNTHETIC IMAGE - procedurally generated phantom, not a real patient"
    ds.BurnedInAnnotation = "NO"
    ds.PatientIdentityRemoved = "NO"
    return ds


def set_pixels(ds, arr, photometric="MONOCHROME2"):
    ds.SamplesPerPixel = 3 if photometric == "RGB" else 1
    ds.PhotometricInterpretation = photometric
    ds.Rows, ds.Columns = arr.shape[:2]
    if photometric == "RGB":
        ds.PlanarConfiguration = 0
        ds.BitsAllocated = ds.BitsStored = 8; ds.HighBit = 7
        arr = arr.astype(np.uint8)
    else:
        bits = 16 if arr.dtype != np.uint8 else 8
        ds.BitsAllocated = bits; ds.BitsStored = bits; ds.HighBit = bits - 1
        arr = arr.astype(np.uint16 if bits == 16 else np.uint8)
    ds.PixelRepresentation = 0
    ds.PixelData = arr.tobytes()
