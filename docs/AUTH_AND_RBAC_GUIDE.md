# NIDEC LIVE PRODUCTION & QUALITY MANAGEMENT SYSTEM
# AUTHENTICATION & ROLE-BASED ACCESS CONTROL (RBAC) GUIDE

**Version:** 1.0.0-enterprise  
**Security Standard:** RFC 7519 (JWT), NIST 800-63B  

---

## 1. Authentication Architecture

- **Token Mechanism:** Stateless JSON Web Tokens (JWT) signed with HMAC-SHA256 (`HS256`).
- **Token Delivery:** HTTP `Authorization: Bearer <token>` header for REST endpoints; query parameter `?token=<token>` for WebSocket handshakes.
- **Expiry:** Configurable token TTL (default: 480 minutes / 8 hours matching shift duration).
- **Session Storage:** Tokens are stored in browser `sessionStorage`, cleared on window close or explicit logout.

---

## 2. Role Hierarchy & Permission Matrix

| Role | Production Entry | Supervisor Approval | NC Logging | NC Status Transition | NC Ticket Closure | Excel Migration | User Administration |
|:---|:---:|:---:|:---:|:---:|:---:|:---:|:---:|
| **Operator** | Yes | No | Yes | No | No | No | No |
| **Supervisor** | Yes | **Yes** | Yes | Yes | No | View only | No |
| **Quality Engineer** | View only | No | Yes | **Yes** | **Yes** | View only | No |
| **Management** | View only | View only | View only | View only | View only | View only | No |
| **Administrator** | **Yes** | **Yes** | **Yes** | **Yes** | **Yes** | **Yes** | **Yes** |

---

## 3. Server-Side Enforcement Rules

1. **Client Identity Ignored:** The backend never trusts client-supplied `user_id` or `user_role` fields in request bodies. Identity is extracted cryptographically from verified JWT payload claims (`sub`, `user_id`, `role`).
2. **Quality Ticket Closure:** Restricted exclusively to `Quality Engineer` and `Administrator`. Any attempt by other roles returns HTTP 403 Forbidden.
3. **Approval Integrity:** Operators cannot approve their own or peers' motor test runs.
