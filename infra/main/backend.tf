# Remote state in S3 with DynamoDB locking.
#
# Currently DISABLED — using local state for the first end-to-end pipeline run.
# Re-enable AFTER you've run `infra/bootstrap` to create the S3 bucket + lock table.
#
# To enable:
#   1) cd ../bootstrap && terraform init && terraform apply   (creates the bucket)
#   2) Uncomment the backend block below, replace REPLACE_ME-tf-state with the bucket name
#   3) cd ../main && terraform init -migrate-state            (moves state to S3)
#
# terraform {
#   backend "s3" {
#     bucket         = "REPLACE_ME-tf-state"
#     key            = "flask-3tier/dev/terraform.tfstate"
#     region         = "ap-south-1"
#     dynamodb_table = "terraform-locks"
#     encrypt        = true
#   }
# }
