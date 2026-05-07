# RabbitMQ Cluster Operator Makefile
# This Makefile provides recipes for managing RabbitMQ operator CRDs and release files

# Version variables - set these to target specific versions
# If not set, defaults to 'latest'
CLUSTER_OPERATOR_VERSION ?= v2.17.2
MESSAGING_TOPOLOGY_VERSION ?= v1.18.1

# GitHub release URLs
ifeq ($(CLUSTER_OPERATOR_VERSION),latest)
CLUSTER_OPERATOR_URL = https://github.com/rabbitmq/cluster-operator/releases/latest/download/cluster-operator.yml
else
CLUSTER_OPERATOR_URL = https://github.com/rabbitmq/cluster-operator/releases/download/$(CLUSTER_OPERATOR_VERSION)/cluster-operator.yml
endif

ifeq ($(MESSAGING_TOPOLOGY_VERSION),latest)
MESSAGING_TOPOLOGY_URL = https://github.com/rabbitmq/messaging-topology-operator/releases/latest/download/messaging-topology-operator.yaml
else
MESSAGING_TOPOLOGY_URL = https://github.com/rabbitmq/messaging-topology-operator/releases/download/$(MESSAGING_TOPOLOGY_VERSION)/messaging-topology-operator.yaml
endif

.PHONY: download-releases download-cluster-operator download-messaging-topology extract-crds extract-cluster-crds extract-messaging-crds clean-crds clean-releases clean-all test-queue deploy-test-pod rmq-cmd cleanup-test-pod help

# Default target
help:
	@echo "Available targets:"
	@echo "  download-releases   - Download both operator release files"
	@echo "  download-cluster-operator - Download cluster operator release file"
	@echo "  download-messaging-topology - Download messaging topology operator release file"
	@echo "  extract-crds        - Extract all CRDs from release files"
	@echo "  extract-cluster-crds - Extract cluster operator CRDs only"
	@echo "  extract-messaging-crds - Extract messaging topology operator CRDs only"

	@echo "  test-queue          - Test RabbitMQ queue functionality (publish/consume)"
	@echo "  deploy-test-pod     - Deploy test pod for RabbitMQ testing"
	@echo "  rmq-cmd             - Execute RabbitMQ command with credentials"
	@echo "                        Usage: make rmq-cmd SECRET=secret-name HOSTNAME=hostname CMD=\"command\""
	@echo "  cleanup-test-pod    - Remove test pod"
	@echo "  clean-crds          - Clean up generated CRD files"
	@echo "  clean-releases      - Clean up downloaded release files"
	@echo "  clean-all          - Clean up both CRD and release files"
	@echo "  help               - Show this help message"
	@echo ""
	@echo "Version variables:"
	@echo "  CLUSTER_OPERATOR_VERSION    - Set to target specific cluster operator version (default: latest)"
	@echo "  MESSAGING_TOPOLOGY_VERSION  - Set to target specific messaging topology version (default: latest)"
	@echo ""
	@echo "Examples:"
	@echo "  make download-releases"
	@echo "  make download-releases CLUSTER_OPERATOR_VERSION=v2.16.1 MESSAGING_TOPOLOGY_VERSION=v1.17.4"
	@echo "  make extract-crds"
	@echo "  make test-queue"
	@echo "  make deploy-test-pod"
	@echo "  make rmq-cmd SECRET=rabbitmq-asset-solutions-admin-user-credentials HOSTNAME=rabbitmq-asset-solutions CMD=\"list vhosts\""
	@echo "  make rmq-cmd SECRET=rabbitmq-asset-solutions-admin-user-credentials HOSTNAME=rabbitmq-asset-solutions CMD=\"list queues\""

# Download both release files
download-releases: download-cluster-operator download-messaging-topology

# Download cluster operator release file
download-cluster-operator:
	@echo "Downloading cluster operator release (version: $(CLUSTER_OPERATOR_VERSION))..."
	@rm -f cluster-operator.yml
	@curl -fsSL -o cluster-operator.yml "$(CLUSTER_OPERATOR_URL)"
	@echo "Downloaded cluster-operator.yml"

# Download messaging topology operator release file
download-messaging-topology:
	@echo "Downloading messaging topology operator release (version: $(MESSAGING_TOPOLOGY_VERSION))..."
	@rm -f messaging-topology-operator.yaml
	@curl -fsSL -o messaging-topology-operator.yaml "$(MESSAGING_TOPOLOGY_URL)"
	@echo "Downloaded messaging-topology-operator.yaml"

# Extract all CRDs from both release files
extract-crds: cluster-operator.yml messaging-topology-operator.yaml extract-cluster-crds extract-messaging-crds

# Extract CRDs from cluster-operator.yml
extract-cluster-crds: cluster-operator.yml
	@echo "Extracting cluster operator CRDs..."
	@mkdir -p crds/cluster-operator
	@# Use yq to split the cluster-operator.yml file and extract only CRDs
	@yq eval-all 'select(.kind == "CustomResourceDefinition")' cluster-operator.yml > crds/cluster-operator/cluster.yaml
	@echo "Cluster operator CRDs extracted to crds/cluster-operator/cluster.yaml"

# Extract CRDs from messaging-topology-operator.yaml
extract-messaging-crds: messaging-topology-operator.yaml
	@echo "Extracting messaging topology operator CRDs..."
	@mkdir -p crds/messaging-topology-operator
	@# Use yq to extract individual CRDs by name
	@yq eval-all 'select(.kind == "CustomResourceDefinition" and .metadata.name == "bindings.rabbitmq.com")' messaging-topology-operator.yaml > crds/messaging-topology-operator/binding.yaml
	@yq eval-all 'select(.kind == "CustomResourceDefinition" and .metadata.name == "exchanges.rabbitmq.com")' messaging-topology-operator.yaml > crds/messaging-topology-operator/exchange.yaml
	@yq eval-all 'select(.kind == "CustomResourceDefinition" and .metadata.name == "federations.rabbitmq.com")' messaging-topology-operator.yaml > crds/messaging-topology-operator/federation.yaml
	@yq eval-all 'select(.kind == "CustomResourceDefinition" and .metadata.name == "operatorpolicies.rabbitmq.com")' messaging-topology-operator.yaml > crds/messaging-topology-operator/operatorpolicy.yaml
	@yq eval-all 'select(.kind == "CustomResourceDefinition" and .metadata.name == "permissions.rabbitmq.com")' messaging-topology-operator.yaml > crds/messaging-topology-operator/permission.yaml
	@yq eval-all 'select(.kind == "CustomResourceDefinition" and .metadata.name == "policies.rabbitmq.com")' messaging-topology-operator.yaml > crds/messaging-topology-operator/policy.yaml
	@yq eval-all 'select(.kind == "CustomResourceDefinition" and .metadata.name == "queues.rabbitmq.com")' messaging-topology-operator.yaml > crds/messaging-topology-operator/queue.yaml
	@yq eval-all 'select(.kind == "CustomResourceDefinition" and .metadata.name == "schemareplications.rabbitmq.com")' messaging-topology-operator.yaml > crds/messaging-topology-operator/schemareplication.yaml
	@yq eval-all 'select(.kind == "CustomResourceDefinition" and .metadata.name == "shovels.rabbitmq.com")' messaging-topology-operator.yaml > crds/messaging-topology-operator/shovel.yaml
	@yq eval-all 'select(.kind == "CustomResourceDefinition" and .metadata.name == "superstreams.rabbitmq.com")' messaging-topology-operator.yaml > crds/messaging-topology-operator/superstream.yaml
	@yq eval-all 'select(.kind == "CustomResourceDefinition" and .metadata.name == "topicpermissions.rabbitmq.com")' messaging-topology-operator.yaml > crds/messaging-topology-operator/topicpermission.yaml
	@yq eval-all 'select(.kind == "CustomResourceDefinition" and .metadata.name == "users.rabbitmq.com")' messaging-topology-operator.yaml > crds/messaging-topology-operator/user.yaml
	@yq eval-all 'select(.kind == "CustomResourceDefinition" and .metadata.name == "vhosts.rabbitmq.com")' messaging-topology-operator.yaml > crds/messaging-topology-operator/vhost.yaml
	@echo "Messaging topology operator CRDs extracted to crds/messaging-topology-operator/"

# Auto-download rule for cluster-operator.yml if it doesn't exist
cluster-operator.yml:
	@echo "cluster-operator.yml not found, downloading..."
	@$(MAKE) download-cluster-operator

# Auto-download rule for messaging-topology-operator.yaml if it doesn't exist
messaging-topology-operator.yaml:
	@echo "messaging-topology-operator.yaml not found, downloading..."
	@$(MAKE) download-messaging-topology

# Clean up generated CRD files
clean-crds:
	@echo "Cleaning up CRD files..."
	@rm -f crds/cluster-operator/cluster.yaml
	@rm -f crds/messaging-topology-operator/*.yaml
	@echo "CRD files cleaned up"

# Clean up downloaded release files
clean-releases:
	@echo "Cleaning up downloaded release files..."
	@rm -f cluster-operator.yml messaging-topology-operator.yaml
	@echo "Release files cleaned up"

# Clean up all generated and downloaded files
clean-all: clean-crds clean-releases
	@echo "All files cleaned up"

# Deploy test pod for RabbitMQ testing
deploy-test-pod:
	@echo "Deploying RabbitMQ test pod..."
	@kubectl delete pod rabbitmq-test-client --ignore-not-found=true
	@echo "Waiting for old pod to be fully deleted..."
	@kubectl wait --for=delete pod/rabbitmq-test-client --timeout=60s 2>/dev/null || true
	@kubectl run rabbitmq-test-client --image=rabbitmq:4-management --restart=Never -- sleep 3600
	@echo "✅ Test client pod deployed! Use 'kubectl exec -it rabbitmq-test-client -- sh' to access it."
	@echo "Note: You'll need to manually set credentials from secrets user-example-user-credentials"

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

# Test RabbitMQ queue functionality
test-queue:
	@echo "Testing RabbitMQ queue functionality..."
	@echo "1. Waiting for RabbitMQ cluster to be ready..."
	@kubectl wait --for=condition=Ready pod -l app.kubernetes.io/name=example-rabbit --timeout=300s
	@echo "2. Waiting for queue to be ready..."
	@kubectl wait --for=condition=Ready queue/test --timeout=120s
	@echo "3. Checking if test client pod exists..."
	@if ! kubectl get pod rabbitmq-test-client >/dev/null 2>&1; then \
		echo "Test client pod not found. Deploying test client pod first..."; \
		$(MAKE) deploy-test-pod; \
	else \
		echo "Test client pod found."; \
	fi
	@echo "4. Waiting for user to be ready..."
	@kubectl wait --for=condition=Ready user/user-example --timeout=120s
	@echo "5. Getting user credentials from secret..."
	@export USER_USERNAME=$$(kubectl get secret user-example-user-credentials -o jsonpath='{.data.username}' | base64 -d) && \
	export USER_PASSWORD=$$(kubectl get secret user-example-user-credentials -o jsonpath='{.data.password}' | base64 -d) && \
	echo "6. Verifying RabbitMQ connection..." && \
	kubectl exec rabbitmq-test-client -- rabbitmqadmin -H example-rabbit -u $$USER_USERNAME -p $$USER_PASSWORD list vhosts && \
	echo "7. Publishing multiple test messages to queue..." && \
	kubectl exec rabbitmq-test-client -- rabbitmqadmin -H example-rabbit -u $$USER_USERNAME -p $$USER_PASSWORD publish routing_key=test-queue payload="Test message 1 - $$(date)" && \
	kubectl exec rabbitmq-test-client -- rabbitmqadmin -H example-rabbit -u $$USER_USERNAME -p $$USER_PASSWORD publish routing_key=test-queue payload="Test message 2 - $$(date)" && \
	kubectl exec rabbitmq-test-client -- rabbitmqadmin -H example-rabbit -u $$USER_USERNAME -p $$USER_PASSWORD publish routing_key=test-queue payload="Test message 3 - $$(date)" && \
	echo "7a. Checking queue status immediately after publishing (should show 3 messages)..." && \
	kubectl exec rabbitmq-test-client -- rabbitmqadmin -H example-rabbit -u $$USER_USERNAME -p $$USER_PASSWORD list queues && \
	echo "8. Consuming first message from queue..." && \
	kubectl exec rabbitmq-test-client -- rabbitmqadmin -H example-rabbit -u $$USER_USERNAME -p $$USER_PASSWORD get queue=test-queue ackmode=ack_requeue_false && \
	echo "8a. Checking queue status after consuming 1 message (should show 2 remaining)..." && \
	kubectl exec rabbitmq-test-client -- rabbitmqadmin -H example-rabbit -u $$USER_USERNAME -p $$USER_PASSWORD list queues && \
	echo "8b. Consuming second message..." && \
	kubectl exec rabbitmq-test-client -- rabbitmqadmin -H example-rabbit -u $$USER_USERNAME -p $$USER_PASSWORD get queue=test-queue ackmode=ack_requeue_false && \
	echo "8c. Consuming third message..." && \
	kubectl exec rabbitmq-test-client -- rabbitmqadmin -H example-rabbit -u $$USER_USERNAME -p $$USER_PASSWORD get queue=test-queue ackmode=ack_requeue_false && \
	echo "9. Verifying queue is empty after consuming all messages..." && \
	kubectl exec rabbitmq-test-client -- rabbitmqadmin -H example-rabbit -u $$USER_USERNAME -p $$USER_PASSWORD list queues
	@echo "✅ Queue test completed successfully!"

# Clean up test pod
cleanup-test-pod:
	@echo "Removing test pod..."
	@kubectl delete pod rabbitmq-test-client --ignore-not-found=true
	@echo "Test pod removed"