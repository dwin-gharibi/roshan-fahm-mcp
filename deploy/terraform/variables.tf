variable "namespace" {
  description = "Kubernetes namespace to deploy into."
  type        = string
  default     = "roshan-fahm-mcp"
}

variable "create_namespace" {
  description = "Whether to create the namespace."
  type        = bool
  default     = true
}

variable "image" {
  description = "Container image (repository:tag)."
  type        = string
  default     = "roshan-fahm-mcp:0.1.0"
}

variable "replicas" {
  description = "Number of replicas (ignored when autoscaling is enabled)."
  type        = number
  default     = 2
}

variable "default_instance" {
  description = "Instance used when a tool call omits 'instance'."
  type        = string
  default     = "default"
}

variable "log_level" {
  description = "Log level."
  type        = string
  default     = "INFO"
}

variable "instances" {
  description = "Map of instance name to Fahm endpoint config."
  type = map(object({
    base_url   = optional(string, "https://fahm.roshan-ai.ir/api")
    token      = optional(string)
    username   = optional(string)
    password   = optional(string)
    verify_ssl = optional(bool, true)
  }))
  sensitive = true
  default = {
    default = {
      base_url = "https://fahm.roshan-ai.ir/api"
    }
  }
}

variable "service_port" {
  description = "Service port for the streamable-http transport."
  type        = number
  default     = 8000
}

variable "ingress" {
  description = "Optional ingress configuration."
  type = object({
    enabled     = bool
    class_name  = optional(string, "nginx")
    host        = string
    annotations = optional(map(string), {})
  })
  default = {
    enabled = false
    host    = "roshan-fahm-mcp.example.com"
  }
}

variable "autoscaling" {
  description = "Optional horizontal pod autoscaler configuration."
  type = object({
    enabled      = bool
    min_replicas = optional(number, 2)
    max_replicas = optional(number, 6)
    target_cpu   = optional(number, 80)
  })
  default = {
    enabled = false
  }
}

variable "resources" {
  description = "Container resource requests/limits."
  type = object({
    requests = optional(map(string), { cpu = "100m", memory = "128Mi" })
    limits   = optional(map(string), { cpu = "1", memory = "512Mi" })
  })
  default = {}
}
