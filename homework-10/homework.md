## Homework 10: Kubernetes and Model Serving

In this homework we deploy the same lead-scoring API from Homework 5 to a
local Kubernetes cluster created with `kind`. The 2026 release fixes the image
tag, application port, service selector, resource requests, and HPA bounds.
The checked-in manifests are executable starting points; there are no
references to the 2025 directory or to a prior model.

## Build the 2026 image

From the repository root:

```bash
cd cohorts/2026/homework/05-deployment # or use your own homework directory
docker build -t zoomcamp-model:2026-hw10 .
docker run --rm -p 9696:9696 zoomcamp-model:2026-hw10
```

![LocalSetup_1](/homework-10/img/10_local_setup_1.png)

![LocalSetup_2](/homework-10/img/10_local_setup_2.png)

In another terminal, verify the API:

```bash
python q6_test.py # or `uv run python q6_test.py`, if using uv
```

The request uses a complete 2026 lead record and the response schema is:

```json
{
  "conversion_probability": 0.0,
  "conversion": false
}
```

The probability is deterministic for the checked-in artifact. Stop the local
container before creating the Kubernetes service, then move to the manifest
directory:

```bash
cd ../10-kubernetes # or use your own homework directory
```

## Question 1 — local container schema

Run the container and `q6_test.py`. Report `conversion_probability` rounded to
three decimal places. The grader accepts an absolute error of `0.005`.

### The answer - Q1

![Q1_Answer](/homework-10/img/10_q1_answer.png)

```bash
{'conversion\_probability': 0.769799, 'conversion': True} Conversion Probability: 0.770
```

## Installing `kubectl` and `kind`

Install `kubectl` and `kind` using their official installation instructions if
they are not already available. Record their versions in your notes. Version
checks are setup diagnostics, not graded answers, because the client binaries
are maintained independently of this homework.

## Question 2 — environment check

Run:

```bash
kind --version
kubectl version --client
```

Record the output. Do not submit a version-specific multiple-choice answer.

### The answer - Q2

![Q2_Answer](/homework-10/img/10_q2_answer.png)

```bash
kind version 0.33.0
Client Version: v1.34.1
Kustomize Version: v5.7.1
```

## Create a cluster

Use a named cluster so that the commands do not accidentally target an
unrelated local cluster:

```bash
kind create cluster --name mlzoomcamp-2026
kubectl cluster-info --context kind-mlzoomcamp-2026
```

![Q3_setup1](/homework-10/img/10_q3_setup1.png)

![Q3_setup2](/homework-10/img/10_q3_setup2.png)

## Question 3 — Kubernetes primitives

What is the smallest deployable computing unit that Kubernetes creates and
manages?

- Node
- **Pod <-- The Answer**
- Deployment
- Service

### The answer - Q3
**The Four Primitives Fit Together**

```
External / Internal Client
         │
         ▼
   [ Service ]       ──► Stable entry point & load balancer (routes traffic by label)
         │
         ▼
  [ Deployment ]     ──► Manages N identical Pod replicas (same image, config, scaling)
         │
         ▼
     [ Pod ]         ──► Smallest deployable unit (≈ 1 container + ports + CPU/RAM limits)
         │
         ▼
     [ Node ]        ──► Physical/virtual machine providing CPU & RAM (e.g., EC2, Kind)

```

**Pod** is the smallest unit we deploy and scale.

## Question 4 — default service type

List the services in the new cluster:

```bash
kubectl get services --context kind-mlzoomcamp-2026
```

What is the `TYPE` of the service named `kubernetes`?

- `NodePort`
- **`ClusterIP` <-- The Answer**
- `ExternalName`
- `LoadBalancer`

This is a property of the named kind cluster's default service, not of an
external cloud provider.

### The answer - Q4

![Q4_Answer](/homework-10/img/10_q4_answer.png)

`ClusterIP` is the default Kubernetes service type, it exposes the service only on an internal IP inside the cluster rather than to the outside world. This `kubernetes` service is created automatically by `kind` as part of the default cluster setup.

## Question 5 — load the local image

Kind nodes cannot automatically see images in the host Docker daemon. Load the
exact image into the named cluster:

```bash
kind load docker-image zoomcamp-model:2026-hw10 \
  --name mlzoomcamp-2026
```

Which command performs this operation?

- `kind create cluster`
- `kind build node-image`
- **`kind load docker-image` <-- The Answer**
- `kubectl apply`

### The answer - Q5

**Explanation**: Because `kind` runs cluster nodes inside isolated Docker containers, those nodes cannot see images stored in our host machine's Docker daemon. 

Without running `kind load docker-image`, Kubernetes tries to pull `zoomcamp-model:2026-hw10` from a remote registry, fails, and leaves the pod stuck in `ErrImagePull`.

## Question 6 — deploy the API

Apply the checked-in deployment:

```bash
kubectl apply -f deployment.yaml --context kind-mlzoomcamp-2026
kubectl rollout status deployment/subscription --context kind-mlzoomcamp-2026
kubectl get pods --context kind-mlzoomcamp-2026
```

![Q6_setup1](/homework-10/img/10_q6_setup1.png)

![Q6_setup2](/homework-10/img/10_q6_setup2.png)

![Q6_setup3](/homework-10/img/10_q6_setup3.png)

The deployment uses image `zoomcamp-model:2026-hw10`, listens on container port
`9696`, and has a readiness probe on `/health`.

What value is used for the container port?

- `80`
- `8080`
- `9000`
- **`9696` <-- The Answer**

### The answer - Q6

**Explanation**: `deployment.yaml` instructs Kubernetes to run `zoomcamp-model:2026-hw10`, expose container port **9696** (the port FastAPI/Uvicorn listens on from Homework 5), and configure a readiness probe on `/health`. Kubernetes uses `/health` probes to confirm the container is ready before sending traffic to it.

## Question 7 — expose the deployment

Apply the checked-in service:

```bash
kubectl apply -f service.yaml --context kind-mlzoomcamp-2026
kubectl get service subscription --context kind-mlzoomcamp-2026
```

![Q7_setup1](/homework-10/img/10_q7_setup1.png)

The service deliberately uses `ClusterIP`, which works on every kind install;
we will access it with port forwarding rather than relying on a cloud
`LoadBalancer` implementation.

Which selector value routes traffic to the deployment?

- `app: api`
- **`app: subscription` <-- The Answer**
- `app: lead-scoring`
- `app: zoomcamp-model`

Forward the service port and run the same client:

```bash
kubectl port-forward service/subscription 9696:80 \
  --context kind-mlzoomcamp-2026
python ../05-deployment/q6_test.py # or use your own homework directory
```

The probability should match Question 1 within `0.005`.

![Q7_setup2](/homework-10/img/10_q7_setup2.png)

![Q7_setup3](/homework-10/img/10_q7_setup3.png)

### The answer - Q7
**Explanation**:
* **How selectors work**: A Kubernetes `Service` uses `spec.selector` to find pods with matching `metadata.labels`—here, `app: subscription` connects `service/subscription` to the pods created by `deployment/subscription`.
* **Why** **ClusterIP** **\+** **port-forward** **?** `service.yaml` deliberately uses `ClusterIP` rather than `LoadBalancer`, because a `LoadBalancer` stays `<pending>` on `kind` without extra tooling like MetalLB or a cloud provider.
* The selector value is declared in `service.yaml` on **line 8**.

![Q7_Answer](/homework-10/img/10_q7_answer.png)

## Autoscaling

The supplied `hpa.yaml` uses the current `autoscaling/v2` API and declares a
fixed range of one to three replicas:

```bash
kubectl apply -f hpa.yaml --context kind-mlzoomcamp-2026
kubectl get hpa subscription-hpa --context kind-mlzoomcamp-2026
```

If the CPU target is `unknown`, the cluster needs a metrics-server installation
and the HPA cannot yet make a scaling decision. This is an infrastructure
status, not an answer to submit.

## Question 8 — HPA configuration

What `maxReplicas` is declared in `hpa.yaml`?

- `1`
- `2`
- **`3` <-- The Answer**
- `4`

This checks the version-controlled configuration instead of asking how many
replicas happened to appear during an uncontrolled load test. As an optional
experiment, run a loop that posts requests to the forwarded service and watch
`kubectl get hpa subscription-hpa --watch`; the observed replica count is not
graded.

### The answer - Q8
**Explanation**:
* The supplied `hpa.yaml` uses the `autoscaling/v2` API and sets a fixed scaling range of **1 to 3 replicas**.
* **Why might CPU show** **`<unknown>`** **?** An HPA needs `metrics-server` installed in the cluster to read pod CPU usage. If `metrics-server` is not installed in your `kind` cluster, `kubectl get hpa` shows **`<unknown>`** for CPU.
* The `maxReplicas` is declared in `hpa.yaml` on **line 11**.

![Q8_Answer](/homework-10/img/10_q8_answer.png)

## Clean up

When finished:

```bash
kind delete cluster --name mlzoomcamp-2026
```

![CleanUp](/homework-10/img/10_x_cleanup.png)

## Complete Homework 10 Answers

* Q1: **0.770**
* Q2: 
  ```
  kind version 0.33.0
  Client Version: v1.34.1
  Kustomize Version: v5.7.1
  ```
* Q3: **Pod**
* Q4: **`ClusterIP`**
* Q5: **`kind load docker-image`**
* Q6: **`9696`**
* Q7: **`app: subscription`**
* Q8: **`3`**
---
