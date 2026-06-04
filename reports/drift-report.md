# Architecture Drift Report

System: commerce-platform  
Generated At: 2026-06-04T12:00:00Z  
Runtime Window: 24h

## Summary

Total Observed Dependencies: 5  
Total Violations: 3  
Missing Observed Dependencies: 6

| Risk | Count |
|---|---:|
| Critical | 3 |
| High | 0 |
| Medium | 0 |
| Low | 0 |

## Violations


### 1. Cross Service Database Access

**Source:** checkout-service  
**Target:** inventory-db  
**Risk:** Critical  
**Score:** 90  

checkout-service directly accesses inventory-db, which is owned by inventory-service.

**Recommended remediation:**  
Route inventory-db access through inventory-service or expose an approved data product.

---

### 2. Restricted Data Boundary Violation

**Source:** recommendation-service  
**Target:** orders-db  
**Risk:** Critical  
**Score:** 100  

recommendation-service directly accesses restricted data in orders-db.

**Recommended remediation:**  
Expose approved customer or business aggregates through a governed data product.

---

### 3. Forbidden Dependency

**Source:** inventory-service  
**Target:** payment-service  
**Risk:** Critical  
**Score:** 85  

inventory-service is explicitly forbidden from calling payment-service.

**Recommended remediation:**  
Move the dependency behind an approved orchestration or gateway boundary.

---





## Mermaid Dependency Graph

```mermaid
graph TD
  checkout-service --> order-service
  checkout-service --> payment-service
  checkout-service -. violation .-> inventory-db
  recommendation-service -. violation .-> orders-db
  inventory-service -. violation .-> payment-service
```