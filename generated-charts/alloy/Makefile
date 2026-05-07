REPO := grafana
REPO_URL := https://grafana.github.io/helm-charts
CHART := grafana/alloy
CHART_PATH := alloy

update-version:
	@rm -rf $(CHART_PATH) chart
	@helm repo add $(REPO) $(REPO_URL) || true
	@helm repo update $(REPO)
	@VERSION=$$(helm search repo $(CHART) --versions | head -n2 | tail -n1 | awk '{print $$2}') && \
	 echo "Pulling $(CHART) version $${VERSION}" && \
	 helm pull $(CHART) --version $${VERSION} --untar 
	@mv $(CHART_PATH) chart
