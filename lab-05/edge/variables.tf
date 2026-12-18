variable "docker_host" {
  description = "Docker daemon address"
  type        = string
}

variable "bind_ip" {
  description = "IP address used to publish the edge port"
  type        = string
  default     = "127.0.0.1"
}

variable "port" {
  description = "Host port exposed by the edge proxy"
  type        = number
  default     = 8080
}