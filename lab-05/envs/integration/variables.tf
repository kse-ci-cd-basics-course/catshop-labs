variable "docker_host" {
  description = "Docker daemon address"
  type        = string
}

variable "image" {
  description = "Application image pinned by digest"
  type        = string
}

variable "git_sha" {
  description = "Git commit used to build the image"
  type        = string
}

variable "image_digest" {
  description = "Digest of the application image"
  type        = string
}

variable "db_password" {
  description = "Integration database password"
  type        = string
  sensitive   = true
}

variable "app_secret" {
  description = "Integration application secret"
  type        = string
  sensitive   = true
}

variable "cat_greeting" {
  description = "Greeting displayed by the application"
  type        = string
}

variable "log_level" {
  type    = string
  default = "info"
}

variable "cats_per_page" {
  type    = number
  default = 3
}