variable "environment" {
  description = "Environment name"
  type        = string
}

variable "image" {
  description = "Application image pinned by digest"
  type        = string

  validation {
    condition     = can(regex("@sha256:[0-9a-f]{64}$", var.image))
    error_message = "The application image must be pinned by a sha256 digest."
  }
}

variable "git_sha" {
  description = "Git commit baked into the image"
  type        = string
}

variable "image_digest" {
  description = "Digest of the deployed image"
  type        = string
}

variable "db_password" {
  description = "Environment-specific database password"
  type        = string
  sensitive   = true
}

variable "app_secret" {
  description = "Environment-specific application secret"
  type        = string
  sensitive   = true
}

variable "cat_greeting" {
  description = "Greeting displayed by the catalogue"
  type        = string
}

variable "log_level" {
  description = "Application log level"
  type        = string
  default     = "info"
}

variable "cats_per_page" {
  description = "Number of cats per catalogue page"
  type        = number
  default     = 3
}

variable "edge_network_name" {
  description = "Name of the shared network created by edge"
  type        = string
  default     = "lab05-edge"
}