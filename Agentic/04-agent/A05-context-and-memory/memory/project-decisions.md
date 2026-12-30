# A Dark World — Durable Design Decisions Memory

| Key | Confirmed Rule | Source |
| :--- | :--- | :--- |
| `DyingVsFlickering` | Gộp Dying là đầu mức Flickering (1-30); 4 mức: Dead/Flickering/Burning/Roaring | `FEAT-01` |
| `SoulKnightPixelRule` | 16x16/24x24px, 1px outline #141013, 2-4 stepped keyframes on 24fps timeline | `adarkworld-pixel-asset-gen` |
| `RoadEncounterRule` | Đường mòn giảm tỷ lệ Random Encounter; chỉ bỏ hoàn toàn sau khi nâng cấp | `FEAT-04` |
| `WebGLStorageRule` | Cấm System.IO & Thread.Sleep; dùng PlayerPrefs/IndexedDB + Time.deltaTime | `CTX-02` |
