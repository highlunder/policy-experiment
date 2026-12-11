from policy_engine.types import Dataset, Decision, Policy, Result


def check(result: Result, policy: Policy, dataset: Dataset) -> Decision:
    raise NotImplementedError("the rules land in the check-rules pull request")
