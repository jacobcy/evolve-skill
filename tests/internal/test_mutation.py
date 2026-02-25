"""Tests for mutation engine."""

import pytest
from datetime import datetime

from evolve_engine.internal.mutation import (
    create_config_change_mutation,
    create_file_patch_mutation,
)
from evolve_engine.internal.mutation.schema import (
    ConfigChange,
    FilePatch,
    Mutation,
    MutationPlan,
    MutationType,
)


class TestConfigChangeMutation:
    """Test config change mutation creation."""

    def test_create_config_change(self):
        """Test creating a config change mutation."""
        mutation = create_config_change_mutation(
            key="evolution.survival_cost",
            new_value=0.3,
            old_value=0.5,
            scope="global",
            reason="Reduce economic pressure",
        )

        assert isinstance(mutation, Mutation)
        assert mutation.type == MutationType.CONFIG_CHANGE
        assert mutation.config_change is not None
        assert mutation.config_change.key == "evolution.survival_cost"
        assert mutation.config_change.new_value == 0.3
        assert mutation.config_change.old_value == 0.5

    def test_config_change_defaults(self):
        """Test config change with default values."""
        mutation = create_config_change_mutation(
            key="test.key",
            new_value=True,
        )

        assert mutation.config_change.scope == "global"
        assert "Update test.key" in mutation.description


class TestFilePatchMutation:
    """Test file patch mutation creation."""

    def test_create_file_patch(self):
        """Test creating a file patch mutation."""
        patch_content = """--- a/file.py
+++ b/file.py
@@ -1,5 +1,5 @@
 def hello():
-    return "world"
+    return "universe"
"""
        mutation = create_file_patch_mutation(
            file_path="src/file.py",
            patch_content=patch_content,
            reason="Update greeting",
        )

        assert isinstance(mutation, Mutation)
        assert mutation.type == MutationType.FILE_PATCH
        assert mutation.file_patch is not None
        assert mutation.file_patch.target_file == "src/file.py"
        assert "--- a/file.py" in mutation.file_patch.patch_content


class TestMutationPlan:
    """Test mutation plan creation and manipulation."""

    def test_create_plan(self):
        """Test creating a mutation plan."""
        plan = MutationPlan(
            id="plan-123",
            description="Test plan",
            created_at=datetime.utcnow().isoformat(),
            created_by="test",
        )

        assert plan.id == "plan-123"
        assert plan.description == "Test plan"
        assert len(plan.mutations) == 0

    def test_add_mutation(self):
        """Test adding mutations to a plan."""
        plan = MutationPlan(
            id="plan-123",
            description="Test plan",
            created_at=datetime.utcnow().isoformat(),
            created_by="test",
        )

        mutation = create_config_change_mutation(
            key="test.key",
            new_value="value",
        )

        plan.add_mutation(mutation)

        assert len(plan.mutations) == 1
        assert plan.mutations[0].config_change.key == "test.key"

    def test_get_mutations_by_type(self):
        """Test filtering mutations by type."""
        plan = MutationPlan(
            id="plan-123",
            description="Test plan",
            created_at=datetime.utcnow().isoformat(),
            created_by="test",
        )

        plan.add_mutation(create_config_change_mutation(
            key="config1",
            new_value="value1",
        ))
        plan.add_mutation(create_config_change_mutation(
            key="config2",
            new_value="value2",
        ))

        config_mutations = plan.get_mutations_by_type(MutationType.CONFIG_CHANGE)
        assert len(config_mutations) == 2


class TestValidationResult:
    """Test validation result model."""

    def test_validation_success(self):
        """Test successful validation result."""
        result = ValidationResult(
            success=True,
            errors=[],
            warnings=["Consider adding more documentation"],
            mutation_id="mut-123",
        )

        assert result.success is True
        assert len(result.errors) == 0
        assert len(result.warnings) == 1

    def test_validation_failure(self):
        """Test failed validation result."""
        result = ValidationResult(
            success=False,
            errors=["File does not exist", "Invalid syntax"],
            warnings=[],
            mutation_id="mut-123",
        )

        assert result.success is False
        assert len(result.errors) == 2
