variable "prefix" {
  type    = string
  default = "aigw"
}

variable "environment" {
  type    = string
  default = "dev"
}

variable "location" {
  type    = string
  default = "westeurope"
}

variable "tags" {
  type = map(string)
  default = {
    project = "ai-governance-gateway"
  }
}

variable "enable_defender" {
  type        = bool
  default     = false
  description = "Turn on Defender for Cloud plans for Key Vault and Container Registry. These plans are subscription-wide and billed. CI does not apply this stack."
}
