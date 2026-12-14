# Project discussion record

Recorded December 14, 2026 (America/New_York).

This document captures the discussion so far. BeforeSubmit is the current recommended direction; the user has requested documentation before proceeding, but has not yet explicitly selected the idea or authorized implementation.

## Starting point

The workspace initially contained the four-page assignment brief, `final-fall-26.pdf`, with no application source code. We reviewed the brief and discussed a small application that could meet the class requirements and have value beyond the course.

The assignment is for CSC/DA/AI 410/510, Fall 2026. It is due December 15, 2026, at 11:59 p.m. Eastern.

## User priorities

The user wants an application that:

- Solves a real problem people actually need help with.
- Starts small and avoids unnecessary complexity.
- Can be expanded after the class project.
- Meets the assignment requirements.
- Avoids storing sensitive information for now.
- Has a clear reason for people to try it and return to it.

The user asked for an attention-engineering perspective: identify a recognizable need, communicate the payoff quickly, and give people a practical reason to use the product. The proposed approach is to earn repeat use through useful outcomes and recurring tasks.

## Assignment requirements

The PDF remains the authoritative source. The following is a working summary.

### Application and hosting

- Build a prototype cloud application for a specific user and real-world problem.
- Run the web frontend, database backend, and vLLM backend on AWS, using free-tier resources as directed by the brief.
- Serve an open-weight model through vLLM's OpenAI-compatible endpoint.
- Keep the database and vLLM endpoints inaccessible from the public internet.
- Route model requests through the application's access controls.
- Keep credentials out of the repository.

### Accounts and access

- Use username/password authentication, without email or self-registration.
- Implement a one-time command run on the app host or in its container to create the initial administrator.
- Prompt for the admin username and password, save a hashed password and admin role, and exit without creating another admin if one already exists.
- Allow the administrator to create and delete regular accounts.
- Enforce account-management permissions on the server.
- Require an authenticated session for model requests and access to saved results.
- Enforce ownership of saved results on the server.
- Provide logout that ends access through that session.
- Deleting an account must end access through existing sessions and prevent future login.

### Persistence and verification

- Associate saved results with their owners in persistent database storage.
- Preserve saved results across application restarts.
- Demonstrate admin creation of a regular account and regular-user login in a separate browser session.
- Generate and save a result, log out, and verify new model requests require login.
- Restart the application, sign back in, and retrieve the saved result.
- Verify a regular user's account-management request is denied and creates no account.
- Delete the regular user as admin; verify its existing session loses access and its credentials no longer work.
- Trace a successful application-to-vLLM request, record the model name, and measure an operational observation such as full-response latency with measurement context.

### Deliverables

- One GitHub repository containing source, dependencies, and deployment configuration, accessible to Dr. Kelley (`RichardKelley` if private).
- README proposal describing the user, problem, example workflow, cloud dependencies, and why those resources matter.
- Architecture sketch showing request flow, component locations, and publicly reachable endpoints.
- Deployment instructions, settings with secret placeholders, model setup, and the exact initial-admin command.
- Shutdown instructions for resources that incur charges.
- Recorded verification results, an operational measurement, and a design decision supported by prototype evidence.
- Meaningful development commits showing implementation, testing, and revision; a single final upload does not receive full history credit.
- Disclosure of AI-tool use in the README.
- A five-minute video explaining the problem and architecture and demonstrating the required workflow and access checks.
- Repository link submitted through Brightspace and an accessible video link.

## Ideas discussed

### Initial option: practice quiz builder

An early suggestion was to paste lesson text, generate practice questions with answers and supporting passages, review them, and save a quiz. This is also an example idea in the assignment brief. It was not selected.

### Current recommendation: BeforeSubmit

Working name: **BeforeSubmit**. Name availability has not been checked.

Product promise:

> Finished your assignment? Check what you might have missed.

The application turns assignment instructions into an editable, saved submission checklist. Its initial audience is college students who want to catch overlooked requirements before handing in work.

The app organizes requirements; it does not need the student's completed assignment to provide its initial value. Completion is user-reported, not an automated claim that the work satisfies a rubric.

## Proposed first-version workflow

1. An administrator creates a regular account.
2. The student signs in and pastes assignment instructions they are permitted to share.
3. The student clicks **Build my submission checklist**.
4. The application sends the text to its private vLLM deployment.
5. The model extracts requirements, each paired with an exact supporting passage from the supplied instructions.
6. The student reviews and edits the requirements and saves the checklist.
7. The student checks items off and can return after signing in again to continue reviewing unfinished items.

Unclear instructions should be flagged as questions for the instructor. Unspecified details should remain unspecified rather than being invented. Supporting passages need validation against the input; merely asking the model to quote accurately is not a guarantee.

### Example using this course project

| Checklist requirement | Supporting passage from the brief |
| --- | --- |
| Record a five-minute overview | Five-Minute Video Overview |
| Disclose AI use in the README | You must disclose your use of AI tools |
| Verify saved work survives an application restart | Restart the application, sign back in as the regular user, and retrieve the saved result. |

These examples illustrate the interface, not an actual generated or verified application result.

## Why the idea may be useful

- The need is easy to recognize: a student has finished work but is unsure whether every instruction was followed.
- Each new assignment provides another opportunity to use the tool.
- Evidence beside each checklist item helps the user verify why it exists.
- Saved progress gives a reason to return without rebuilding a checklist in a chat conversation.
- Classmates provide an accessible initial group for testing the idea.

The intended first screen should communicate the benefit quickly and lead directly to pasting instructions. The result should make unfinished requirements easy to find and let users finish their check efficiently.

These are product hypotheses. We have not established adoption, retention, willingness to pay, or superiority over existing products.

## Research consulted

Two sources informed the recommendation:

- [UMass Boston Writing Center: Understanding an Assignment](https://www.umb.edu/writingcenter/services-for-students/undergraduate-writing-resources/understanding-an-assignment/) recommends identifying assignment tasks and using them as a checklist before submission. This supports the usefulness of the workflow, not demand for this particular app.
- [Goblin Tools: Magic ToDo](https://goblin.tools/) already offers AI-assisted task breakdown. This establishes relevant competition; generic task breakdown alone is not a sufficient differentiator.

BeforeSubmit's proposed distinction is a focused submission-review workflow with source-backed requirements and saved completion progress. A comprehensive competitor review has not been performed.

## Data boundaries

Proposed stored data:

- Usernames, password hashes, account roles, and necessary session records.
- Assignment instruction text supplied by the user.
- Generated and user-edited checklist content, supporting passages, and completion status.
- Ownership relationships needed to restrict access.

The first version should not require student submissions, grades, school credentials, email addresses, or university integrations. Users should remove names and personal details before pasting and provide only instructions they are permitted to share.

This limits requested data; it does not make all inputs automatically non-sensitive. Account credentials still need secure handling, and pasted text may contain personal or restricted information. Input-retention details have not yet been finalized.

## Scope proposed for the class prototype

Core user workflow:

**Paste instructions -> extract requirements -> review/edit -> save -> check off -> return later.**

Supporting requirements include administrator account management, server-side authentication and ownership checks, persistent storage, private model access, and the deployment checks in the brief.

Later expansion possibilities:

- PDF input.
- Rubric categories.
- Reusable checklist templates.
- Shared checklists with appropriate permissions.

These expansion ideas are not part of the initial implementation commitment.

## Proposed validation

Test the first useful version with five classmates using real assignment instructions they are permitted to share. Observe:

- Whether it extracts requirements accurately and links them to the correct source text.
- Whether it identifies a requirement the student had overlooked.
- Whether students understand and correct the checklist without assistance.
- Whether they return to it before submission or use it for another assignment.

No user testing has occurred yet.

## Open decisions and feasibility checks

- Confirm whether BeforeSubmit is the user's chosen direction.
- Verify which AWS resources are available under the applicable free-tier allowance and whether suitable hardware can run vLLM and an appropriate model.
- Select and test the model before relying on its extraction quality or response time.
- Decide the application stack, database, deployment layout, and session implementation.
- Set input-length limits suitable for the available model and hardware.
- Decide how source quotations and structured model output will be validated.
- Finalize data retention and user deletion behavior for saved work and sessions.
- Choose the smallest interface and implementation that can be completed and demonstrated by the deadline.

No stack, model, AWS instance, budget, or deployment has been selected or verified. No application has been implemented or deployed. The immediate next step is to settle the product direction and resolve the model-hosting feasibility question.
