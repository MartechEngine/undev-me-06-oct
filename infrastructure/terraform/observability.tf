# Observability Configuration for Martech Engine

# Prometheus metrics collection for GKE
resource "google_monitoring_monitored_project" "primary" {
  metrics_scope = "projects/${var.project_id}"
  name          = "projects/${var.project_id}"
  provider      = google-beta
}

# Custom metric for application-specific monitoring
resource "google_monitoring_metric_descriptor" "app_requests" {
  description = "Application HTTP requests"
  display_name = "App HTTP Requests"
  type = "custom.googleapis.com/app/http_requests"
  metric_kind = "CUMULATIVE"
  value_type  = "INT64"
  unit        = "1"
  labels {
    key = "method"
    value_type = "STRING"
    description = "HTTP method"
  }
  labels {
    key = "status"
    value_type = "STRING"
    description = "HTTP status code"
  }
  provider = google-beta
}

# Custom metric for application errors
resource "google_monitoring_metric_descriptor" "app_errors" {
  description = "Application errors"
  display_name = "App Errors"
  type = "custom.googleapis.com/app/errors"
  metric_kind = "CUMULATIVE"
  value_type  = "INT64"
  unit        = "1"
  labels {
    key = "severity"
    value_type = "STRING"
    description = "Error severity"
  }
  labels {
    key = "component"
    value_type = "STRING"
    description = "Application component"
  }
  provider = google-beta
}

# Alert policy for high error rate
resource "google_monitoring_alert_policy" "high_error_rate" {
  display_name = "High Application Error Rate - ${var.environment}"
  combiner     = "OR"
  
  conditions {
    display_name = "High error rate condition"
    condition_threshold {
      filter     = "metric.type=\"custom.googleapis.com/app/errors\" resource.type=\"k8s_container\""
      duration   = "300s"
      comparison = "COMPARISON_GT"
      threshold_value = var.environment == "prod" ? 10 : 5
      trigger {
        count = 1
      }
      aggregations {
        alignment_period   = "60s"
        per_series_aligner = "ALIGN_RATE"
      }
    }
  }
  
  notification_channels = google_monitoring_notification_channel.email[*].name
  
  alert_strategy {
    auto_close = "604800s"
  }
  
  severity = "ERROR"
  
  labels = local.labels
  provider = google-beta
}

# Notification channel for alerts
resource "google_monitoring_notification_channel" "email" {
  count        = var.environment == "prod" ? 1 : 0
  display_name = "Email Notification - ${var.environment}"
  type         = "email"
  labels = {
    email_address = "alerts@martech-engine.com"
  }
  force_delete = false
  provider     = google-beta
}

# Uptime check for application health
resource "google_monitoring_uptime_check_config" "app_health" {
  display_name = "Application Health Check - ${var.environment}"
  timeout      = "10s"
  period       = "300s"
  
  http_check {
    path           = "/health"
    port           = 80
    request_method = "GET"
    use_ssl        = true
    validate_ssl   = true
  }
  
  monitored_resource {
    type = "uptime_url"
    labels = {
      host = var.domain_name
    }
  }
  
  checker_type = "STATIC_IP_CHECKERS"
  
  content_matchers {
    content = "OK"
    matcher = "CONTAINS_STRING"
  }
  
  labels = local.labels
  provider = google-beta
}

# Alert policy for uptime check failure
resource "google_monitoring_alert_policy" "uptime_check_failure" {
  display_name = "Application Uptime Check Failure - ${var.environment}"
  combiner     = "OR"
  
  conditions {
    display_name = "Uptime check failure condition"
    condition_monitoring_query_language {
      query    = "fetch uptimecheck.googleapis.com/uptime_check/check_passed | filter (resource.host == '${var.domain_name}') | align rate(1m) | every 1m | group_by [], [value_check_passed_aggregate: aggregate(value.check_passed)] | condition value_check_passed_aggregate < 1"
      duration = "120s"
      trigger {
        count = 1
      }
    }
  }
  
  notification_channels = google_monitoring_notification_channel.email[*].name
  
  alert_strategy {
    auto_close = "604800s"
  }
  
  severity = "CRITICAL"
  
  labels = local.labels
  provider = google-beta
}
