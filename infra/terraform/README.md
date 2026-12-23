# Terraform

The existing AWS backup-bucket infrastructure-as-code remains at its original path. It defines a versioned S3 bucket and lifecycle retention configuration, with workspace-derived naming.

No Terraform state was moved, and no init, plan, apply or destroy was performed. Validate with Terraform in an authorized environment and review account, region, workspace, retention and backup-data requirements before making changes.
