# Dry run first (preview changes)
python project_extractor.py /path/to/your/terraform-project --dry-run

# Show folder tree + dry run
python project_extractor.py /path/to/your/terraform-project --dry-run --show-tree

# Export file list
python project_extractor.py /path/to/your/terraform-project --export-list files.txt --dry-run

# Actually copy and rename files
python project_extractor.py /path/to/your/terraform-project --output ./flattened

# Use different separator (default is __)
python project_extractor.py /path/to/project --output ./flat --separator "-"
```

**What it does:**
- Scans for Terraform files (`.tf`, `.tfvars`), Azure DevOps pipelines (`.yml`, `.yaml`), and common config files
- Renames files by prepending folder path: `modules/network/main.tf` → `modules__network__main.tf`
- Skips `.git`, `.terraform`, `node_modules` directories

**Example output:**
```
modules/network/main.tf      → modules__network__main.tf
pipelines/ci/build.yml       → pipelines__ci__build.yml
environments/dev/terraform.tfvars → environments__dev__terraform.tfvars