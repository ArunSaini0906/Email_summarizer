terraform {
  required_version = ">= 1.5.0"
}

variable "environment" {
  type        = string
  description = "Deployment environment name"
  default     = "production"
}

variable "region" {
  type        = string
  description = "Cloud region"
  default     = "us-east-1"
}

variable "image_uri" {
  type        = string
  description = "Container image URI for the FastAPI service"
}

output "architecture_notes" {
  value = "Provision an API service, Redis cache, and optional CDN for extension assets from this root module."
}
