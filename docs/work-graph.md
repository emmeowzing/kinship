<!-- witful-work-graph:begin -->

```mermaid
---
config: {"flowchart": {"rankSpacing": 90, "subGraphTitleMargin": {"bottom": 24, "top": 0}}, "layout": "dagre", "theme": "base", "themeVariables": {"edgeLabelBackground": "#F8F9F4", "lineColor": "#647D8B", "primaryTextColor": "#243746"}}
---
flowchart TB
    subgraph n9af211329b2fc82e5efe906062c730082819b23fe8394bc435e0b1bf0458eb54["`account: emmeowzing`"]
        subgraph n244210e48437b6556980a70249a99369934a352429034cef9d7bd253b3bf2c01["`project: Kinship`"]
            subgraph nfc613b4dfd6736a7bd268c8a0e74ed0d1c04a959f59dd74ef2874983fd443fc9["`branch: Protected master (protected)`"]
                n1b158839f8aa339e89bb50b1603e90ec68e0fd5565fe10a7cb32729fddf7070a["check: Required CI gate (required)"]
            end
            nbfa062de040f55a15ce910800757061ec3d2fc31d6b7c72d9fa02b75a9ad1133["publication: Family explorer on GitHub Pages (deployment pending)"]
            n66f62d1807d3821a3865f2573b69c74be033f1341240ac861fefc6d430bff5e0["branch: Burial research and explorer navigation (active)"]
        end
    end
    n66f62d1807d3821a3865f2573b69c74be033f1341240ac861fefc6d430bff5e0 -->|based on| nfc613b4dfd6736a7bd268c8a0e74ed0d1c04a959f59dd74ef2874983fd443fc9
    nbfa062de040f55a15ce910800757061ec3d2fc31d6b7c72d9fa02b75a9ad1133 -->|depends on| nfc613b4dfd6736a7bd268c8a0e74ed0d1c04a959f59dd74ef2874983fd443fc9
    nbfa062de040f55a15ce910800757061ec3d2fc31d6b7c72d9fa02b75a9ad1133 -->|depends on| n1b158839f8aa339e89bb50b1603e90ec68e0fd5565fe10a7cb32729fddf7070a
    click n1b158839f8aa339e89bb50b1603e90ec68e0fd5565fe10a7cb32729fddf7070a href "https://github.com/emmeowzing/kinship/actions/workflows/ci.yml" "Open recorded work" _blank
    click nbfa062de040f55a15ce910800757061ec3d2fc31d6b7c72d9fa02b75a9ad1133 href "https://github.com/emmeowzing/kinship/deployments" "Open recorded work" _blank
    click n66f62d1807d3821a3865f2573b69c74be033f1341240ac861fefc6d430bff5e0 href "https://github.com/emmeowzing/kinship/tree/feat/relationship-hover" "Open recorded work" _blank
    classDef work fill:#F8F9F4,stroke:#647D8B,color:#243746
    style n9af211329b2fc82e5efe906062c730082819b23fe8394bc435e0b1bf0458eb54 fill:#F8F9F4,stroke:#829B85,color:#243746
    class n1b158839f8aa339e89bb50b1603e90ec68e0fd5565fe10a7cb32729fddf7070a work
    style nfc613b4dfd6736a7bd268c8a0e74ed0d1c04a959f59dd74ef2874983fd443fc9 fill:#F8F9F4,stroke:#829B85,color:#243746
    class nbfa062de040f55a15ce910800757061ec3d2fc31d6b7c72d9fa02b75a9ad1133 work
    style n244210e48437b6556980a70249a99369934a352429034cef9d7bd253b3bf2c01 fill:#F8F9F4,stroke:#829B85,color:#243746
    class n66f62d1807d3821a3865f2573b69c74be033f1341240ac861fefc6d430bff5e0 work
    linkStyle 0 stroke:#829B85,color:#243746
    linkStyle 1 stroke:#647D8B,color:#243746
    linkStyle 2 stroke:#647D8B,color:#243746
```

Containment shows ownership; arrows name recorded relationships.

Associated work:

- [account: emmeowzing](<https://github.com/emmeowzing>)
- [check: Required CI gate](<https://github.com/emmeowzing/kinship/actions/workflows/ci.yml>)
- [branch: Protected master](<https://github.com/emmeowzing/kinship/tree/master>)
- [publication: Family explorer on GitHub Pages](<https://github.com/emmeowzing/kinship/deployments>)
- [project: Kinship](<https://github.com/emmeowzing/kinship>)
- [branch: Burial research and explorer navigation](<https://github.com/emmeowzing/kinship/tree/feat/relationship-hover>)

<!-- witful-work-graph:end -->
