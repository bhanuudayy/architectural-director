"""Optional advisory OpenCV metric, never an approval decision."""


def compare_edges(reference, candidate):
    try:
        import cv2
    except ImportError:
        return {
            "available": False,
            "limitation": "OpenCV optional; use actual image review",
        }
    a = cv2.imread(str(reference), 0)
    b = cv2.imread(str(candidate), 0)
    if a is None or b is None:
        raise ValueError("unreadable comparison image")
    b = cv2.resize(b, (a.shape[1], a.shape[0]))
    aa = cv2.Canny(a, 100, 200) > 0
    bb = cv2.Canny(b, 100, 200) > 0
    return {
        "available": True,
        "edge_overlap": float((aa & bb).sum() / max(1, (aa | bb).sum())),
        "advisory_only": True,
        "limitation": "Viewpoint, lighting and occlusion confound comparisons; not geometry proof.",
    }
