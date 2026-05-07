REPO := argo-workflows
REPO_URL := https://argoproj.github.io/argo-helm
CHART := argo/argo-workflows
CHART_PATH := argo-workflows

update-version:
	@rm -rf $(CHART_PATH) chart
	@helm repo add $(REPO) $(REPO_URL) || true
	@helm repo update $(REPO)
	@VERSION=$$(helm search repo $(CHART) --versions | head -n2 | tail -n1 | awk '{print $$2}') && \
	 echo "Pulling $(CHART) version $${VERSION}" && \
	 helm pull $(CHART) --version $${VERSION} --untar 
	@cp -r $(CHART_PATH)/* .
	@rm -rf $(CHART_PATH)/
