# -----------------------------------------------------------------------------
# ECR (Elastic Container Registry) REPOSITORY
# -----------------------------------------------------------------------------
data "aws_ecr_repository" "main" {
  name = "${var.project_name}-app-${var.environment}"
}

# -----------------------------------------------------------------------------
# ECS TASK DEFINITION
# The blueprint for your application container. Defines the image, CPU, memory,
# roles, and port mappings.
# -----------------------------------------------------------------------------
resource "aws_ecs_task_definition" "main" {
  family                   = "${var.project_name}-task-${var.environment}"
  network_mode             = "awsvpc"
  requires_compatibilities = ["FARGATE"]
  cpu                      = var.task_cpu
  memory                   = var.task_memory
  execution_role_arn       = aws_iam_role.ecs_task_execution_role.arn
  task_role_arn            = aws_iam_role.ecs_task_role.arn

  container_definitions = jsonencode([{
    name      = "${var.project_name}-container"
    image     = "${data.aws_ecr_repository.main.repository_url}:latest"
    essential = true

    portMappings = [{
      containerPort = var.container_port
      hostPort      = var.container_port
      protocol      = "tcp"
    }]

    # Environment variables for database and application configuration
    environment = concat([
      { name = "DB_HOST", value = var.db_endpoint },
      { name = "DB_NAME", value = var.db_name },
      { name = "DB_USER", value = var.db_username },
      { name = "DB_PORT", value = "5432" },
      { name = "PORT", value = tostring(var.container_port) },
      { name = "REDIS_HOST", value = var.redis_endpoint },
      { name = "REDIS_PORT", value = tostring(var.redis_port) },
      { name = "ENVIRONMENT", value = var.environment },
      { name = "DB_SECRET_ARN", value = var.db_password_secret_arn },
      { name = "COGNITO_REGION", value = var.cognito_region },
      { name = "COGNITO_USER_POOL_ID", value = var.cognito_user_pool_id },
      { name = "COGNITO_CLIENT_ID", value = var.cognito_client_id },
      { name = "FLASK_SECRET_KEY", value = var.flask_secret_key }
      ],
      concat(
        var.email_queue_url != "" ? [
          { name = "EMAIL_QUEUE_URL", value = var.email_queue_url }
        ] : [],
        var.sqs_log_queue_url != "" ? [
          { name = "SQS_LOG_QUEUE_URL", value = var.sqs_log_queue_url }
        ] : [],
        var.sqs_log_dlq_url != "" ? [
          { name = "SQS_LOG_DLQ_URL", value = var.sqs_log_dlq_url }
        ] : []
      )
    )

    # Secrets from AWS Secrets Manager
    secrets = [
      {
        name      = "DB_PASSWORD",
        valueFrom = var.db_password_secret_arn
      }
    ]

    # CloudWatch Logs configuration
    logConfiguration = {
      logDriver = "awslogs"
      options = {
        "awslogs-group"         = "/ecs/${var.project_name}-${var.environment}"
        "awslogs-region"        = data.aws_region.current.name
        "awslogs-stream-prefix" = "ecs"
        "awslogs-create-group"  = "true"
      }
    }

  }])
}

# Data source for current region
data "aws_region" "current" {}

# -----------------------------------------------------------------------------
# ECS SERVICE
# Runs and maintains a specified number of instances of a task definition
# simultaneously in an ECS cluster.
# -----------------------------------------------------------------------------
resource "aws_ecs_service" "main" {
  name                   = "${var.project_name}-service-${var.environment}"
  cluster                = var.ecs_cluster_name
  task_definition        = aws_ecs_task_definition.main.arn
  launch_type            = "FARGATE"
  desired_count          = 2
  enable_execute_command = true

  network_configuration {
    subnets         = var.private_subnet_ids
    security_groups = [var.ecs_security_group_id]
  }

  load_balancer {
    target_group_arn = aws_lb_target_group.main.arn
    container_name   = "${var.project_name}-container"
    container_port   = var.container_port
  }

  # Health check grace period to give container time to start
  health_check_grace_period_seconds = 120

  depends_on = [aws_lb_listener_rule.main]

  # Ignore changes to desired_count since auto scaling will manage it
  lifecycle {
    ignore_changes = [desired_count]
  }
}

# -----------------------------------------------------------------------------
# AUTO SCALING TARGET
# Defines the scalable dimension for the ECS service
# -----------------------------------------------------------------------------
resource "aws_appautoscaling_target" "ecs_target" {
  max_capacity       = var.max_capacity
  min_capacity       = var.min_capacity
  resource_id        = "service/${var.ecs_cluster_name}/${aws_ecs_service.main.name}"
  scalable_dimension = "ecs:service:DesiredCount"
  service_namespace  = "ecs"
}

# -----------------------------------------------------------------------------
# AUTO SCALING POLICY - CPU Based
# Scales based on average CPU utilization
# -----------------------------------------------------------------------------
resource "aws_appautoscaling_policy" "ecs_policy_cpu" {
  name               = "${var.project_name}-cpu-scaling-${var.environment}"
  policy_type        = "TargetTrackingScaling"
  resource_id        = aws_appautoscaling_target.ecs_target.resource_id
  scalable_dimension = aws_appautoscaling_target.ecs_target.scalable_dimension
  service_namespace  = aws_appautoscaling_target.ecs_target.service_namespace

  target_tracking_scaling_policy_configuration {
    predefined_metric_specification {
      predefined_metric_type = "ECSServiceAverageCPUUtilization"
    }
    target_value = var.cpu_target_value
  }
}

# -----------------------------------------------------------------------------
# AUTO SCALING POLICY - Memory Based
# Scales based on average memory utilization  
# -----------------------------------------------------------------------------
resource "aws_appautoscaling_policy" "ecs_policy_memory" {
  name               = "${var.project_name}-memory-scaling-${var.environment}"
  policy_type        = "TargetTrackingScaling"
  resource_id        = aws_appautoscaling_target.ecs_target.resource_id
  scalable_dimension = aws_appautoscaling_target.ecs_target.scalable_dimension
  service_namespace  = aws_appautoscaling_target.ecs_target.service_namespace

  target_tracking_scaling_policy_configuration {
    predefined_metric_specification {
      predefined_metric_type = "ECSServiceAverageMemoryUtilization"
    }
    target_value = var.memory_target_value
  }
}

