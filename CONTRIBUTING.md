# Contribuer

## Git flow

| Branche | Rôle | Règle |
|---|---|---|
| `main` | Versions publiées (une version = un état cité dans le mémoire) | Ne reçoit que des fusions de `release/*` ou `hotfix/*`, chacune étiquetée `vX.Y.Z` |
| `develop` | Intégration | Reçoit les `feature/*` par fusion `--no-ff` (ou pull request) |
| `feature/<lot>-<sujet>` | Un lot du plan de travail (`PILOTAGE.md` §8) | Part de `develop`, y revient quand les tests passent |
| `release/X.Y.Z` | Gel avant publication : rapports régénérés, version incrémentée | Fusionnée dans `main` et `develop` |
| `hotfix/<sujet>` | Correction urgente sur `main` | Fusionnée dans `main` et `develop` |

## Messages de commit

Format [Conventional Commits](https://www.conventionalcommits.org/fr/) : `feat:`, `fix:`, `docs:`, `test:`,
`refactor:`, `chore:`, `ci:`, `bench:` (nouveau résultat de benchmark). Portée facultative : `feat(ocr): …`.

## Avant de pousser

```bash
make lint test
```

La CI rejoue le lint, les tests et un mini-benchmark sur un corpus de 40 documents.

## Données et résultats

- Les données (`data/`) ne sont **jamais** versionnées dans git : elles se régénèrent de façon déterministe
  depuis la configuration et la graine. Leur empreinte est inscrite dans chaque rapport.
- Les rapports (`reports/*.md`) **sont** versionnés : ce sont les livrables du mémoire.
