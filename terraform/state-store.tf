terraform {
  required_providers {
    aws = {
      source  = "hashicorp/aws"
      version = "~> 5.0"
    }
  }

  # backend "s3" {
  #   bucket         = var.tfstate_bucket_name
  #   key            = "global/scrooge-crm/terraform.tfstate"
  #   region         = var.aws_region
  #   dynamodb_table = var.tfstate_table_name
  #   encrypt        = true
  # }
}