# Coding Agent Rules & Guidelines (AGENTS.md)

Welcome, AI Engineer. You are responsible for implementing features in **CommerceForge**.
Adhere strictly to the following architectural, engineering, and quality rules.

---

## 1. Core Architectural Rules

1. **Modular Monolith:** Do not introduce microservices or separate backend repositories.
2. **Domain Boundaries:** Django apps represent discrete business domains (`accounts`, `catalog`, `inventory`, `orders`, `payments`, `delivery`, `refunds`, `notifications`, `whatsapp`, `chatbot`, `store`).
3. **API Conventions:** All endpoints must live under `/api/v1/`.
4. **Thin Views:** Never put business workflows in views or serializers.
5. **Services & Selectors:**
   - Put all state mutations and business logic in `services.py`.
   - Put all complex database queries in `selectors.py`.
6. **Concurrency & Locking:** Always use database transactions and row-level locking (`select_for_update`) for stock allocation, checkout, and inventory adjustments.
7. **Generic Modeling:** Never hardcode apparel-specific fields (e.g. `size`, `color`) on `Product`. Use `ProductAttribute`, `ProductAttributeValue`, and `ProductVariant`.
8. **Never Trust Frontend Payments:** Orders are only confirmed after backend server-to-server verification or validated webhook processing with signature verification and idempotency protection.
9. **Controlled Chatbot Access:** Never give LLMs or chatbots unrestricted SQL/database access. Use explicit, audited tool calls with parameter validation.
10. **State Management on Frontend:** Use **TanStack Query** for all server state (fetching, caching, mutations) and **Zustand** only for local UI state.

---

## 2. Mandatory Implementation Workflow (10-Step Sequence)

For every task:

1. **STEP 1: Inspect Specifications** – Read the relevant section of `system design`, ADRs, and related docs.
2. **STEP 2: Inspect Existing Code** – Check existing models, services, APIs, and tests.
3. **STEP 3: Identify Dependencies** – Verify schema changes, permissions, and foreign keys.
4. **STEP 4: Implementation Plan** – Produce a concise implementation plan before writing code.
5. **STEP 5: Implement Scope** – Implement only the requested scope without scope creep.
6. **STEP 6: Write Tests** – Add unit and integration tests covering positive, negative, and edge cases.
7. **STEP 7: Format & Lint** – Ensure Python (Ruff/Black) and TypeScript/ESLint rules pass.
8. **STEP 8: Execute Tests** – Run test suites and ensure 100% green status on new features.
9. **STEP 9: Fix Regressions** – Resolve any failures cleanly without hacking around assertions.
10. **STEP 10: Document** – Update documentation and log the task completion report.

---

## 3. Standard Task Completion Format

At the end of each task or prompt execution, provide a report structured as follows:

```markdown
### Task Completion Report: [Task Name]

1. **Summary of What Was Implemented:** Brief description of functional additions.
2. **Files Created:** Full relative file paths.
3. **Files Modified:** Full relative file paths.
4. **Database Migrations Created:** Migration file names and operations.
5. **APIs Added or Changed:** HTTP method, path, and payload/response contract.
6. **Tests Added:** Test file paths and test case names.
7. **Commands Run:** Exact terminal commands executed.
8. **Test Results:** Summary of pass/fail results.
9. **Known Limitations:** Any intentional deferrals or boundary constraints.
10. **Recommended Next Task:** Logical next prompt or WBS item.
```
