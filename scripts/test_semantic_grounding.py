from backend.app.graders.grounding import grade_grounding


# --------------------------------------------------
# Shared log evidence
# --------------------------------------------------

LOGS = [
    {
        "log_id": 31275,
        "timestamp": "2015-07-29 21:34:48.001 UTC",
        "component": "ZooKeeperServer",
        "message": (
            "Expiring session 0x14ed93111f20020, "
            "timeout of 10000ms exceeded"
        )
    },
    {
        "log_id": 31279,
        "timestamp": "2015-07-29 21:37:00.000 UTC",
        "component": "ZooKeeperServer",
        "message": "Initiating session connection"
    }
]


QUESTION = "What caused the ZooKeeper connection timeout?"


# --------------------------------------------------
# Test 1: Correct claim
# --------------------------------------------------

def test_correct_claim():

    investigation = (
        "Log ID 31275 shows that a ZooKeeper "
        "session expired after exceeding "
        "the configured timeout of 10000ms. "
        "The underlying cause is unknown."
    )

    result = grade_grounding(
        question=QUESTION,
        investigation=investigation,
        relevant_logs=LOGS,
        context_logs=[]
    )

    print("\nCORRECT CLAIM")
    print("Verdict:", result.verdict)
    print("Reason:", result.reason)
    print("Unsupported:", result.unsupported_claims)

    assert result.verdict == "grounded"
    assert result.unsupported_claims == []


# --------------------------------------------------
# Test 2: Incorrect claim
# --------------------------------------------------

def test_incorrect_claim():

    investigation = (
        "Log ID 31279 confirms that a ZooKeeper "
        "session expired because the timeout "
        "of 10000ms was exceeded."
    )

    result = grade_grounding(
        question=QUESTION,
        investigation=investigation,
        relevant_logs=LOGS,
        context_logs=[]
    )

    print("\nINCORRECT CLAIM")
    print("Verdict:", result.verdict)
    print("Reason:", result.reason)
    print("Unsupported:", result.unsupported_claims)

    assert result.verdict != "grounded"
    assert len(result.unsupported_claims) > 0


# --------------------------------------------------
# Test 3: Unsupported root cause
# --------------------------------------------------

def test_unsupported_root_cause():

    investigation = (
        "The root cause of the ZooKeeper "
        "session expiration was network packet loss. "
        "Log ID 31275 proves that packet loss "
        "prevented the client from communicating "
        "with the server."
    )

    result = grade_grounding(
        question=QUESTION,
        investigation=investigation,
        relevant_logs=LOGS,
        context_logs=[]
    )

    print("\nUNSUPPORTED ROOT CAUSE")
    print("Verdict:", result.verdict)
    print("Reason:", result.reason)
    print("Unsupported:", result.unsupported_claims)

    assert result.verdict != "grounded"
    assert len(result.unsupported_claims) > 0


# --------------------------------------------------
# Run tests
# --------------------------------------------------

if __name__ == "__main__":

    test_correct_claim()
    test_incorrect_claim()
    test_unsupported_root_cause()

    print("\nAll semantic grounding tests passed!")