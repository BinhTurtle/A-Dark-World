# Unity 6 NUnit & PlayMode Test Templates (`A Dark World`)

## 1. EditMode Pure Logic Skeleton (`<FEAT-XX>EditModeTests.cs`)

```csharp
using NUnit.Framework;

namespace ADarkWorld.Tests.EditMode
{
    public class FEATXXEditModeTests
    {
        // Trace: AC-03 | <source quote>
        [Test]
        public void AC_03_ShortPascalSummary()
        {
            // Arrange -> Act -> Assert
            Assert.Pass("Replace stub when production pure C# class is implemented.");
        }

        // Trace: AC-01 | <source quote>
        [Test]
        [Ignore("Pending S05 decision: clarify unresolved missing_context constants")]
        public void AC_01_PendingDecisionSummary()
        {
            Assert.Inconclusive("Requires confirmed constant from adarkworld-spec-interview.");
        }
    }
}
```

## 2. PlayMode Coroutine & Input System Skeleton (`<FEAT-XX>PlayModeTests.cs`)

```csharp
using System.Collections;
using NUnit.Framework;
using UnityEngine.InputSystem;
using UnityEngine.TestTools;

namespace ADarkWorld.Tests.PlayMode
{
    public class FEATXXPlayModeTests : InputTestFixture
    {
        // Trace: AC-04 | <source quote>
        [UnityTest]
        public IEnumerator AC_04_InputSystemTriggerSummary()
        {
            // Arrange: bind PlayerInput / Keyboard device via InputTestFixture
            // Act: Keyboard.current.eKey or uGUI Button.onClick.Invoke()
            yield return null;
            Assert.Pass("Replace stub when Campfire scene controller is implemented.");
        }
    }
}
```

## 3. WebGL Manual Play-Test Checklist (`<FEAT-XX>WebGLPlayTestChecklist.md`)

Use Markdown checkboxes for `webgl_manual_check` ACs (single-thread browser timers, IndexedDB save persistence across reload, browser audio autoplay unlock, canvas keyboard focus):

```markdown
- [ ] **AC-XX:** <Given / When / Then summary> (`webgl_manual_check`)
```
