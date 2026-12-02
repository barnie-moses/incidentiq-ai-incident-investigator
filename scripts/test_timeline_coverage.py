
from backend.app.graders.deterministic_grounding import (
    verify_timeline_coverage
)


def test_complete_coverage():

    investigation = """
### 2. Incident Timeline

- **Log ID 31275** at 2015-07-29 21:34:48.001 UTC
  Component: ZooKeeperServer
  Event: Session expired.

- **Log ID 31331** at 2015-07-30 16:49:18.001 UTC
  Component: ZooKeeperServer
  Event: Session expired.

### 3. Possible Explanations
The root cause is unknown.
"""

    timestamp_result = {
        "valid": True,
        "verified_ids": ["31275", "31331"]
    }

    component_result = {
        "valid": True,
        "verified_ids": ["31275", "31331"]
    }

    result = verify_timeline_coverage(
        investigation,
        timestamp_result,
        component_result
    )

    print("Complete coverage:", result)

    assert result["valid"] is True
    assert len(result["timeline_ids"]) == 2

    print("Complete coverage test passed!")


def test_missing_timestamp():

    investigation = """
### 2. Incident Timeline

- **Log ID 31275** at 2015-07-29 21:34:48.001 UTC
  Component: ZooKeeperServer
  Event: Session expired.

- **Log ID 31331**
  Component: ZooKeeperServer
  Event: Session expired.

### 3. Possible Explanations
The root cause is unknown.
"""

    timestamp_result = {
        "valid": True,
        "verified_ids": ["31275"]
    }

    component_result = {
        "valid": True,
        "verified_ids": ["31275", "31331"]
    }

    result = verify_timeline_coverage(
        investigation,
        timestamp_result,
        component_result
    )

    print("Missing timestamp:", result)

    assert result["valid"] is False
    assert result["missing_timestamps"] == ["31331"]

    print("Missing timestamp test passed!")


def test_missing_component():

    investigation = """
### 2. Incident Timeline

- **Log ID 31275** at 2015-07-29 21:34:48.001 UTC
  Component: ZooKeeperServer
  Event: Session expired.

- **Log ID 31331** at 2015-07-30 16:49:18.001 UTC
  Event: Session expired.

### 3. Possible Explanations
The root cause is unknown.
"""

    timestamp_result = {
        "valid": True,
        "verified_ids": ["31275", "31331"]
    }

    component_result = {
        "valid": True,
        "verified_ids": ["31275"]
    }

    result = verify_timeline_coverage(
        investigation,
        timestamp_result,
        component_result
    )

    print("Missing component:", result)

    assert result["valid"] is False
    assert result["missing_components"] == ["31331"]

    print("Missing component test passed!")


if __name__ == "__main__":
    test_complete_coverage()
    test_missing_timestamp()
    test_missing_component()

    print("\nAll timeline coverage tests passed!")
