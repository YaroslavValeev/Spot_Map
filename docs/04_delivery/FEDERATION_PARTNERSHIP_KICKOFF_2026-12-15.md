# Kickoff — договоры Федерации × SpotMapExtreme × Club Box

Дата: 2026-12-15  
Заказчик: Ярослав Валеев, ФВЛС Москва

## Deliverables (этот шаг)

| Артефакт | Путь |
|---|---|
| ADR SpotMap | `docs/decisions/ADR-007-federation-infrastructure-contracts.md` |
| Domain model | `docs/architecture/FEDERATION_PARTNERSHIP_DOMAIN.md` |
| JSON Schema draft | `docs/architecture/schemas/federation_partnership.schema.json` |
| DECISIONS дополнение | `docs/00_product/DECISIONS.md` (§ 15.12.2026) |
| ADR зеркало Club Box | `Club Box/docs/decisions/ADR-CB-001-federation-partnership-boundary.md` |

## Границы (кратко)

- SpotMapExtreme — карта и физическая инфраструктура.
- Club Box — организации и клубный ops.
- Partnership Registry — договоры, статусы, capacity, usage, календарь ФВЛС, экономика.
- Карта ≠ членство ≠ аккредитация ≠ договор.
- PRELIMINARY ≠ CONTRACTED.

## Следующие шаги

Сделано 2026-12-16 (см. `FEDERATION_PARTNERSHIP_IMPL_2026-12-16.md`):
1. Draft API + human approve gate (`approve=true` для CONTRACTED/ACTIVE).
2. Пилоты: Sport Station, РГУФК, cable/Энигма, Loaded Аксаково (все не CONTRACTED).
3. Usage → economy export guard (только binding + used_qty).
4. Expiry listing endpoint.
5. Migration `005` **applied on prod** + partnership API deployed (Postgres store).

Ещё нужно:
- Реальные human approve договоров
- Economy canon webhook
- Календарный deep-link M02 (SpotMap L2 approved 2026-12-20)
