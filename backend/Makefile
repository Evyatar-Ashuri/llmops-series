clean-pycache:
	find . -type d -name "__pycache__" -exec rm -r {} +

tree:
	tree -I "__pycache__|.git|.venv|*.pyc"

.PHONY: reset-data

# Delete local Compose application data after an interactive confirmation.
reset-data:
	@"$(abspath $(dir $(lastword $(MAKEFILE_LIST))))/scripts/reset_local_data.sh"