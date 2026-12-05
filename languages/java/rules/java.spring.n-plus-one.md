---
id: java.spring.n-plus-one
dimension: D6
default_severity: Major
applies_to: [spring]
golden: []
---

## Intent
Accessing a lazily-loaded association inside a loop fires one query per row, so latency grows with the result size.

## Detect
A loop over JPA entities that touches a @OneToMany / @ManyToOne association with no fetch join, @EntityGraph, or batch fetching configured.

## Bad
```
for (Order o : orders) {
  System.out.println(o.getCustomer().getName());  // one query per order
}
```

## Good
```
@Query("SELECT o FROM Order o JOIN FETCH o.customer")
List<Order> findAllWithCustomer();  // one query total
```

## Reviewer guidance
- Quantify it: 50 orders cause 51 round-trips.
- The fix is a fetch join, an entity graph, or batch fetching — not parallel streams over the same lazy load.
- Ask whether the outer query needs a page or a limit as a separate question.
