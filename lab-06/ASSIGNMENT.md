# Lab 6 — make it say how it is doing

**Two sections, plus bonuses. Due Friday 18 December, 23:59 Kyiv.** After that, 80% maximum.

**This lab is also the milestone project.** It is worth **10 points like every other lab, plus 40
for the milestone** — not for extra work, but for what the other six labs already built. Section 3
below says exactly what those 40 are read against. Nothing in it asks you to write something new.

Three environments are running and you cannot see any of them. Green pipelines told you the deploy
worked; nothing has told you the application works.

The course runs one observability platform — **a Prometheus and a Loki you do not own**, at
`https://grizik.tech/obs/`. You will not configure it. You will make your application worth
watching and ship its data there, which is the arrangement you will find in every job: the platform
is over there, here is your token, label your data correctly.

Given: `app.py` — and this time **you do change it**, which is the whole first section — plus
`requirements.txt`, `config.alloy.skeleton` with the endpoints filled in and the interesting parts
missing, and `obs/compose.yaml`, a complete platform you can run on your own laptop to see what you
are pushing into.

Your push credentials arrive as two repository secrets. They are the same for all three
environments; the **label** is what separates them.

---

> ### The questions are part of the lab
>
> Every **Answer in your pull request** line below is a question, and an unanswered question is an
> unfinished section. The checks can tell you whether your pipeline works; they cannot tell you
> whether you know why. That half is read, and it is read from your pull-request description.
>
> Answers go in the template's headings — the measurements under **The measurements**, the
> trade-offs under **Alternatives, and the price of what I chose**, the rest under **What I did**.
> One or two lines each. The numbers and the real error text are the evidence; nobody wants an essay.
>
> A pull request with an empty heading is sent back automatically, before anyone reads it.

## Section 1 · The application says something

**Write:** changes to `lab-06/app.py`, `lab-06/requirements.txt`

**What it must achieve:**

- `/metrics` answers in Prometheus format, on every one of your three environments
- it carries a **request counter** labelled with the response status, an **error counter**, and a
  **latency histogram**. Not a gauge of the last request's duration — a histogram, because the
  question is *how slow is the slow end*, and an average cannot answer it
- every line your application writes to stdout is **JSON**, and carries a level, a message and a
  **request id taken from an `X-Request-ID` header** — the same id on every line that belongs to the
  same request. If the header is absent, your application invents one and returns it
- the counter and the histogram move when traffic arrives, and the error counter only moves on
  errors. Make it serve a `500` on purpose once, so you know

**Answer in your pull request:** your histogram's buckets, and why those boundaries and not the defaults ·
one request's log lines pasted, showing the shared id · which of the four golden signals you still
cannot answer from what you expose.

## Section 2 · It arrives, and it is labelled correctly

**Write:** `lab-06/config.alloy`, `lab-06/terraform/**` (the collector, added to your space)

**What it must achieve:**

- **one** collector in your space — not one per environment — scraping all three copies' `/metrics`
  and tailing all three copies' stdout
- everything it ships carries `student` and `env`, and `env` is derived from the container, not
  pasted three times
- your metrics appear in the course **Prometheus**, and your log lines in the course **Loki**, for
  all three environments. The grader sends traffic to your `qa` address, waits, and then asks the
  platform — not your container — whether anything arrived
- **`request_id` is not a Prometheus label.** It belongs inside the log line, where it costs nothing
  and is still searchable. A label whose values are unbounded is how a working Prometheus becomes a
  dead one, and this section fails on it deliberately
- your log lines are parsed, not shipped as opaque text: `level` is a label, the rest stays in the line

**Answer in your pull request:** the LogQL query that finds one of your own requests by its id · which
fields you made labels and which you left in the line, and the rule you used to decide · the
difference between what your collector pushes and what a Prometheus scraping you directly would
have pulled.

---

## Section 3 · The milestone — 40 points, for what you already have

This is the final, and it is not a separate assignment. There is no new stack to build and no
exam. By the time lab 6 is in, your repository contains a pipeline that tests an application,
publishes it by digest, provisions a server with Terraform, deploys the same artifact to three
environments and reports what it is doing. **That whole thing is the milestone.** These 40 points
are the course asking whether it actually holds together, and whether you can say why.

Nothing here is graded from a new artifact. It is graded from your repository, your pull requests
and your pipeline runs — all of which exist already.

### 3a · It still works, end to end — 15 points

One run, from a commit to a running stack, with nothing done by hand.

| | |
|---|---|
| a single pipeline run takes a commit to `dev`, `qa` and `prod` | the same digest in all three — no rebuild per environment |
| `terraform plan` on an unchanged world is **empty** | state is real, remote and locked |
| all three environments answer, and their `/ready` hashes **differ** | configuration is per environment, not copy-pasted |
| metrics and logs for all three arrive at the course platform, labelled | lab 6's own sections, still working |
| nothing in the run is a manual step, a pasted secret or a `local-exec` | the pipeline does the work |

**Re-run it the day you submit.** "It worked last week" is the most expensive sentence in this
course, and a stack the reaper collected is repaired by the run that proves this, not by an
explanation.

### 3b · The answers across all six labs — 15 points

Every lab asked questions in its pull request, and those answers are the half a green check cannot
see. They are read **together**, as one argument: six pull requests that show someone who
understood what they were building, not six that show someone who got it to pass.

Read in particular for:

- the questions you answered **after** something broke, with the real error quoted
- a trade-off you named and priced, rather than one you called a best practice
- somewhere you say what you would do differently with more time or a real budget
- consistency: an answer in lab 5 that contradicts lab 3 is more interesting than either

An empty heading has always been sent back automatically. Here, a heading filled in with nothing
costs marks that the automatic check never took.

### 3c · The setup, judged as a whole — 10 points

The things that are true of a professional pipeline and are invisible in any single lab:

| | |
|---|---|
| no credential in any repository, in any file, in any history | tokens are minted per run |
| state is remote, locked, and never committed | and you can say where it lives |
| deployments are by **digest**, never by tag | the thing tested is the thing shipped |
| `prod` is gated, and the gate is a human or a check | not a branch name |
| secrets differ per environment; code does not | one artifact, three configurations |
| the repository is readable by someone who has never seen it | a README that is true |

### What this is not

It is not a presentation, an exam, or a separate repository. It is not an extra lab. If you have
done the six labs and your pipeline runs, most of these 40 points are already earned — which is the
point of calling it a milestone rather than a final.

**Bonuses on every lab still apply on top**, and they are the cheapest marks in the course.

**Answer in your pull request:** one paragraph, under **What I did** — what your pipeline does
today, from commit to production, in your own words. If you cannot describe it in a paragraph, that
is the finding.

---

## Bonus · reports, cannot cost you marks

**Every bonus is reported in the same pull request**, under the heading it fits. A bonus with a
green check and no answer is not a bonus — the report *is* the work.

### + Run the whole platform yourself

`obs/compose.yaml` is a complete Prometheus, Loki and Grafana. Bring it up on your laptop, point
your collector at it instead, build a dashboard with your own metric names, and paste a screenshot.
Nothing of yours needs to reach the course platform for this one.

### + An alert that actually fires

`lab-06/alerts.yml`, referencing a metric your application really exposes, with a `for:` that is not
zero. Make it fire — generate the condition — and paste the alert. Then say what you would have
paged a human for and what you would not.

### + A metric that came from a log

One LogQL query that turns your log lines into a rate — errors per second, by level. Say what this
answers that your Prometheus counter does not, and what it costs.

### + Keep it to yourself

`/metrics` on a public URL tells strangers your traffic, your error rate and your route names. Close
it, without breaking your own collector. Say what you did and what still leaks.

---

## The thing you are not asked to do

You are not configuring Loki or Prometheus, and it is not because it is too hard. Your share of the
server is 512 MB; a Loki, a Prometheus and a Grafana of your own would not fit beside three copies
of your application, and forty-two log stores with nobody's retention configured is a story the
instructor can tell you about. Writing a retention policy for a store you will never operate teaches
YAML. Choosing what to measure and what to label teaches observability. The second one is this lab.

## Handing it in

Pull request into your own `main`, template filled in, then a **submission issue** in
[catshop-submissions](https://github.com/kse-ci-cd-basics-course/catshop-submissions/issues/new/choose)
with the PR URL. The issue timestamp is your submission time.

A committed credential, or configuration you cannot explain, scores zero.
