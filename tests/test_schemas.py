import pytest
from pydantic import ValidationError

from services.service_a.schemas import (
    AllocationCreate,
    InstanceType,
)


def test_valid_standard_allocation():
    allocation = AllocationCreate(
        resource_id="4315-R1",
        instance_type=InstanceType.STANDARD,
        instance_count=2,
    )

    assert allocation.instance_count == 2


def test_valid_premium_allocation():
    allocation = AllocationCreate(
        resource_id="4315-R2",
        instance_type=InstanceType.PREMIUM,
        instance_count=1,
    )

    assert allocation.instance_type == InstanceType.PREMIUM


def test_reject_more_than_two_instances():
    with pytest.raises(ValidationError):
        AllocationCreate(
            resource_id="4315-R1",
            instance_type="standard",
            instance_count=3,
        )


def test_reject_invalid_resource():
    with pytest.raises(ValidationError):
        AllocationCreate(
            resource_id="INVALID",
            instance_type="standard",
            instance_count=1,
        )


def test_reject_zero_instances():
    with pytest.raises(ValidationError):
        AllocationCreate(
            resource_id="4315-R1",
            instance_type="standard",
            instance_count=0,
        )