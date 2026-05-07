# RabbitMQ Testing Makefile
# This Makefile provides recipes for testing RabbitMQ clusters, queues, and users

# Configuration variables
NAMESPACE ?= asset-solutions
TIMEOUT ?= 300s

# Test configuration
TEST_POD_NAME ?= rabbitmq-test-client
TEST_K8S_QUEUE_NAME ?= rabbitmq-asset-solutions-workflow-events-queue
TEST_QUEUE_NAME ?= automation-workflow-events-queue
TEST_CLUSTER_NAME ?= rabbitmq-asset-solutions
TEST_ADMIN_USER_NAME ?= rabbitmq-asset-solutions-admin

.PHONY: help test-queue test-users deploy-test-pod cleanup-test-pod list-resources check-resources clean-all rmq-cmd

# Default target
help:
	@echo "Available targets:"
	@echo "  test-queue          - Test queue functionality (publish/consume)"
	@echo "  test-users          - Test user authentication and permissions"
	@echo "  deploy-test-pod     - Deploy test client pod for testing"
	@echo "  cleanup-test-pod    - Remove test client pod"
	@echo "  rmq-cmd             - Execute RabbitMQ command with credentials"
	@echo "                        Usage: make rmq-cmd SECRET=secret-name HOSTNAME=hostname CMD=\"command\""
	@echo ""
	@echo "  list-resources      - List all RabbitMQ resources"
	@echo "  check-resources     - Check status of RabbitMQ resources"
	@echo "  clean-all          - Clean up test resources"
	@echo ""
	@echo "Configuration variables:"
	@echo "  NAMESPACE           - Kubernetes namespace (default: $(NAMESPACE))"
	@echo "  TIMEOUT             - Timeout for operations (default: $(TIMEOUT))"
	@echo "  TEST_POD_NAME       - Test client pod name (default: $(TEST_POD_NAME))"
	@echo "  TEST_QUEUE_NAME     - Queue to test (default: $(TEST_QUEUE_NAME))"
	@echo "  TEST_CLUSTER_NAME   - Cluster to test (default: $(TEST_CLUSTER_NAME))"
	@echo "  TEST_ADMIN_USER_NAME - Admin user to test (default: $(TEST_ADMIN_USER_NAME))"
	@echo ""
	@echo "Examples:"
	@echo "  make test-queue NAMESPACE=my-namespace"
	@echo "  make test-users TEST_CLUSTER_NAME=my-cluster"
	@echo "  make deploy-test-pod TEST_POD_NAME=my-test-pod"
	@echo "  make rmq-cmd SECRET=rabbitmq-asset-solutions-admin-user-credentials HOSTNAME=rabbitmq-asset-solutions CMD=\"list queues\""
	@echo "  make rmq-cmd SECRET=rabbitmq-asset-solutions-admin-user-credentials HOSTNAME=rabbitmq-asset-solutions CMD=\"list vhosts\""

# Deploy test client pod  
deploy-test-pod:
	@echo "Deploying RabbitMQ test client pod..."
	@kubectl delete pod $(TEST_POD_NAME) -n $(NAMESPACE) --ignore-not-found=true
	@echo "Waiting for old pod to be fully deleted..."
	@kubectl wait --for=delete pod/$(TEST_POD_NAME) -n $(NAMESPACE) --timeout=60s 2>/dev/null || true
	@kubectl run $(TEST_POD_NAME) -n $(NAMESPACE) --image=rabbitmq:4.1.3-management --restart=Never -- sleep 3600
	@echo "✅ Test client pod deployed! Use 'kubectl exec -it $(TEST_POD_NAME) -n $(NAMESPACE) -- bash' to access it."
	@echo "Note: You'll need to manually set credentials from secrets $(TEST_CLUSTER_NAME)-admin-user-credentials"

# Simple RabbitMQ command execution with parameters
# Usage: make rmq-cmd SECRET=secret-name HOSTNAME=hostname CMD="list vhosts"
# Example: make rmq-cmd SECRET=rabbitmq-asset-solutions-admin-user-credentials HOSTNAME=rabbitmq-asset-solutions CMD="list queues"
rmq-cmd:
	@if [ -z "$(SECRET)" ]; then echo "❌ Error: SECRET parameter is required. Usage: make rmq-cmd SECRET=secret-name HOSTNAME=hostname CMD=\"command\""; exit 1; fi
	@if [ -z "$(HOSTNAME)" ]; then echo "❌ Error: HOSTNAME parameter is required. Usage: make rmq-cmd SECRET=secret-name HOSTNAME=hostname CMD=\"command\""; exit 1; fi
	@if [ -z "$(CMD)" ]; then echo "❌ Error: CMD parameter is required. Usage: make rmq-cmd SECRET=secret-name HOSTNAME=hostname CMD=\"command\""; exit 1; fi
	@echo "Executing: rabbitmqadmin -H $(HOSTNAME) $(CMD)"
	@export USER_USERNAME=$$(kubectl get secret $(SECRET) -o jsonpath='{.data.username}' | base64 -d) && \
	export USER_PASSWORD=$$(kubectl get secret $(SECRET) -o jsonpath='{.data.password}' | base64 -d) && \
	kubectl exec rabbitmq-test-client -- rabbitmqadmin -H $(HOSTNAME) -u $$USER_USERNAME -p $$USER_PASSWORD $(CMD)

# Test queue functionality
test-queue:
	@echo "Testing RabbitMQ queue functionality..."
	@echo "1. Waiting for RabbitMQ cluster to be ready..."
	@kubectl wait --for=condition=Ready pod -l app.kubernetes.io/name=$(TEST_CLUSTER_NAME) --timeout=$(TIMEOUT) -n $(NAMESPACE)
	@echo "2. Waiting for queue to be ready..."
	@kubectl wait --for=condition=Ready queue/$(TEST_K8S_QUEUE_NAME) -n $(NAMESPACE) --timeout=120s
	@echo "3. Checking if test client pod exists..."
	@if ! kubectl get pod $(TEST_POD_NAME) -n $(NAMESPACE) >/dev/null 2>&1; then \
		echo "Test client pod not found. Deploying test client pod first..."; \
		$(MAKE) deploy-test-pod; \
	else \
		echo "Test client pod found."; \
	fi
	@echo "4. Getting admin credentials from secret..."
	@export ADMIN_USERNAME=$$(kubectl get secret $(TEST_ADMIN_USER_NAME)-user-credentials -n $(NAMESPACE) -o jsonpath='{.data.username}' | base64 -d) && \
	export ADMIN_PASSWORD=$$(kubectl get secret $(TEST_ADMIN_USER_NAME)-user-credentials -n $(NAMESPACE) -o jsonpath='{.data.password}' | base64 -d) && \
	echo "5. Verifying admin RabbitMQ connection..." && \
	kubectl exec $(TEST_POD_NAME) -n $(NAMESPACE) -- rabbitmqadmin -H $(TEST_CLUSTER_NAME) -u $$ADMIN_USERNAME -p $$ADMIN_PASSWORD list vhosts && \
	echo "6. Publishing multiple test messages to queue using admin user..." && \
	kubectl exec $(TEST_POD_NAME) -n $(NAMESPACE) -- rabbitmqadmin -H $(TEST_CLUSTER_NAME) -u $$ADMIN_USERNAME -p $$ADMIN_PASSWORD publish routing_key=$(TEST_QUEUE_NAME) payload="Test message 1 - $$(date)" && \
	kubectl exec $(TEST_POD_NAME) -n $(NAMESPACE) -- rabbitmqadmin -H $(TEST_CLUSTER_NAME) -u $$ADMIN_USERNAME -p $$ADMIN_PASSWORD publish routing_key=$(TEST_QUEUE_NAME) payload="Test message 2 - $$(date)" && \
	kubectl exec $(TEST_POD_NAME) -n $(NAMESPACE) -- rabbitmqadmin -H $(TEST_CLUSTER_NAME) -u $$ADMIN_USERNAME -p $$ADMIN_PASSWORD publish routing_key=$(TEST_QUEUE_NAME) payload="Test message 3 - $$(date)" && \
	echo "6a. Checking queue status immediately after publishing (should show 3 messages)..." && \
	kubectl exec $(TEST_POD_NAME) -n $(NAMESPACE) -- rabbitmqadmin -H $(TEST_CLUSTER_NAME) -u $$ADMIN_USERNAME -p $$ADMIN_PASSWORD list queues && \
	echo "7. Consuming first message from queue using admin user..." && \
	kubectl exec $(TEST_POD_NAME) -n $(NAMESPACE) -- rabbitmqadmin -H $(TEST_CLUSTER_NAME) -u $$ADMIN_USERNAME -p $$ADMIN_PASSWORD get queue=$(TEST_QUEUE_NAME) ackmode=ack_requeue_false && \
	echo "7a. Checking queue status after consuming 1 message (should show 2 remaining)..." && \
	kubectl exec $(TEST_POD_NAME) -n $(NAMESPACE) -- rabbitmqadmin -H $(TEST_CLUSTER_NAME) -u $$ADMIN_USERNAME -p $$ADMIN_PASSWORD list queues && \
	echo "7b. Consuming second message..." && \
	kubectl exec $(TEST_POD_NAME) -n $(NAMESPACE) -- rabbitmqadmin -H $(TEST_CLUSTER_NAME) -u $$ADMIN_USERNAME -p $$ADMIN_PASSWORD get queue=$(TEST_QUEUE_NAME) ackmode=ack_requeue_false && \
	echo "7c. Consuming third message..." && \
	kubectl exec $(TEST_POD_NAME) -n $(NAMESPACE) -- rabbitmqadmin -H $(TEST_CLUSTER_NAME) -u $$ADMIN_USERNAME -p $$ADMIN_PASSWORD get queue=$(TEST_QUEUE_NAME) ackmode=ack_requeue_false && \
	echo "8. Verifying queue is empty after consuming all messages..." && \
	kubectl exec $(TEST_POD_NAME) -n $(NAMESPACE) -- rabbitmqadmin -H $(TEST_CLUSTER_NAME) -u $$ADMIN_USERNAME -p $$ADMIN_PASSWORD list queues
	@echo "✅ Queue test completed successfully!"

# Test user authentication and permissions
test-users:
	@echo "Testing RabbitMQ user authentication and permissions..."
	@echo "1. Waiting for users to be ready..."
	@kubectl wait --for=condition=Ready user/$(TEST_ADMIN_USER_NAME) -n $(NAMESPACE) --timeout=120s
	@echo "2. Checking user secrets..."
	@kubectl get secrets -n $(NAMESPACE) | grep user-credentials || echo "User credentials secrets not found"
	@echo "3. Checking if test client pod exists..."
	@if ! kubectl get pod $(TEST_POD_NAME) -n $(NAMESPACE) >/dev/null 2>&1; then \
		echo "Test client pod not found. Deploying test client pod first..."; \
		$(MAKE) deploy-test-pod; \
	fi
	@echo "4. Getting credentials and testing authentication..."
	@export RABBITMQ_USERNAME=$$(kubectl get secret $(TEST_ADMIN_USER_NAME)-user-credentials -n $(NAMESPACE) -o jsonpath='{.data.username}' | base64 -d) && \
	export RABBITMQ_PASSWORD=$$(kubectl get secret $(TEST_ADMIN_USER_NAME)-user-credentials -n $(NAMESPACE) -o jsonpath='{.data.password}' | base64 -d) && \
	echo "5. Listing users via RabbitMQ management..." && \
	kubectl exec $(TEST_POD_NAME) -n $(NAMESPACE) -- rabbitmqadmin -H $(TEST_CLUSTER_NAME) -u $$RABBITMQ_USERNAME -p $$RABBITMQ_PASSWORD list users && \
	echo "6. Testing user permissions..." && \
	kubectl exec $(TEST_POD_NAME) -n $(NAMESPACE) -- rabbitmqadmin -H $(TEST_CLUSTER_NAME) -u $$RABBITMQ_USERNAME -p $$RABBITMQ_PASSWORD list permissions
	@echo "✅ User test completed successfully!"

# List all RabbitMQ resources
list-resources:
	@echo "Listing RabbitMQ resources in namespace $(NAMESPACE):"
	@echo ""
	@echo "=== RabbitMQ Clusters ==="
	@kubectl get rabbitmqclusters -n $(NAMESPACE) -o wide
	@echo ""
	@echo "=== Queues ==="
	@kubectl get queues -n $(NAMESPACE) -o wide
	@echo ""
	@echo "=== Users ==="
	@kubectl get users -n $(NAMESPACE) -o wide
	@echo ""
	@echo "=== Permissions ==="
	@kubectl get permissions -n $(NAMESPACE) -o wide 2>/dev/null || echo "No permissions found"
	@echo ""
	@echo "=== Pods ==="
	@kubectl get pods -n $(NAMESPACE) -l app.kubernetes.io/name=$(TEST_CLUSTER_NAME)
	@echo ""
	@echo "=== Services ==="
	@kubectl get services -n $(NAMESPACE) -l app.kubernetes.io/name=$(TEST_CLUSTER_NAME)

# Check status of RabbitMQ resources
check-resources:
	@echo "Checking RabbitMQ resource status..."
	@echo ""
	@echo "=== RabbitMQ Cluster Status ==="
	@kubectl get rabbitmqclusters -n $(NAMESPACE) -o yaml | yq eval '.items[].status.conditions // "No conditions found"' -
	@echo ""
	@echo "=== Queue Status ==="
	@kubectl get queues -n $(NAMESPACE) -o yaml | yq eval '.items[].status.conditions // "No conditions found"' -
	@echo ""
	@echo "=== User Status ==="
	@kubectl get users -n $(NAMESPACE) -o yaml | yq eval '.items[].status.conditions // "No conditions found"' -

# Clean up test client pod
cleanup-test-pod:
	@echo "Removing test client pod..."
	@kubectl delete pod $(TEST_POD_NAME) -n $(NAMESPACE) --ignore-not-found=true
	@echo "Test client pod removed"

# Clean up all test resources
clean-all: cleanup-test-pod
	@echo "All test resources cleaned up"