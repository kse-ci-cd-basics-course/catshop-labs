# Cache measurements

| Run                | Duration | URL        |
| ------------------ | -------- | ---------- | --------------------------------------------------------------------- |
| Cold (empty cache) |   1m 35s   | cached 0%  | https://github.com/alienmasterr/catshop-labs/actions/runs/46957392036 |
| Warm (cache hit)   |    1m 32s      | cached 33% | https://github.com/alienmasterr/catshop-labs/actions/runs/46957940373 | 

**Saving:** 3s, almost all of it from the `pip install` layer (3.0 s → `CACHED`).

## What the caches did, and why the saving is small

Both caches work. The dependency cache missed in the cold run (`Cache not found for input keys: pip-Linux-bc44…`) and hit on the full key in the warm run, restoring 8 MB in 2 s. The layer cache imported its manifest in both runs; in the cold run `RUN pip install` was built from scratch (`DONE 3.0s`), and in the warm run every step of the Dockerfile after the base image (`WORKDIR`, `COPY requirements.txt`, `RUN pip install`, `COPY app.py`) was reported as `CACHED`. The layer cache also made the cache export itself cheaper: 13.4 s in the cold run, 1.7 s in the warm one, because almost nothing new had to be written. The end-to-end saving is nevertheless only 3 s (1m 35s → 1m 32s), and that is a property of the project, not a fault of the caches. The application has four direct dependencies that install in 3 s from a fast mirror, so the most a layer cache can ever save on `pip install` is those 3 s. The rest of the run is work no cache touches: runner start-up, `setup-buildx` (7 s), pushing the image, and the QA stage, which pulls the image and Postgres and waits for the stack to become healthy. A cache saves time in proportion to how expensive the cached step is, and here the cached steps are cheap. The 33% in the build summary does not mean two thirds of the build was uncached; it is computed over all the build's steps, including ones such as loading the build definition and context that can never be cached. I expect the saving to grow with the project: with heavier dependencies or a system-package layer, the same configuration would skip a much larger step.