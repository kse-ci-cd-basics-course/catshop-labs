variable "docker_host" {
  type        = string
  description = "Docker API endpoint; set by CI as TF_VAR_docker_host"
}

variable "port" {
  type = number
}

variable "bind_ip" {
  type = string
}

variable "web_count" {
  type    = number
  default = 2
}