variable "buckets" {
  description = "A map of S3 buckets to create, with their configurations."
  type = map(object({
    name       = string
    is_website = bool
  }))
}