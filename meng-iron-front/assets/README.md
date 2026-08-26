# Asset slots

Stage 2 remains fully playable without external assets. Future cached assets should use these paths:

```text
assets/
├── tanks/
│   ├── meng_01_body.png
│   └── meng_01_turret.png
├── projectiles/
│   └── plasma_blue.png
├── effects/
└── audio/
```

Body and turret images must remain separate so turret aiming stays independent. Missing optional files must always fall back to procedural rendering.
