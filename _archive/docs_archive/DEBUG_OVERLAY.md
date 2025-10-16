# Quick Debug Guide: Overlay Click-Through

## Is Click-Through Working?

Run the automated test:
```bash
python test_overlay_api.py
```

Look for this output:
```
SUCCESS: Both WS_EX_LAYERED and WS_EX_TRANSPARENT are set!
Test PASSED: Click-through is properly configured!
```

## Manual Testing

Run the interactive test:
```bash
python test_overlay_clickthrough.py
```

1. Click "Create Overlay" button
2. Try clicking the "Click Me!" button through the overlay
3. If the counter increments, click-through is working

## Common Issues

### Issue: Window handle is 0 or None
**Symptom**: `ERROR: Could not get window handle`
**Solution**: Ensure window is fully created before calling `_make_click_through()`
- Add `window.update_idletasks()` and `window.update()` calls
- Add small delay (100ms) before API calls

### Issue: SetWindowLongW fails
**Symptom**: `ERROR: SetWindowLongW failed with error code X`
**Solution**:
- Check if running on Windows (Linux/Mac not supported)
- Verify ctypes is available
- Try running as administrator

### Issue: Flags not set after SetWindowLongW
**Symptom**: `ERROR: WS_EX_TRANSPARENT flag not set after SetWindowLongW!`
**Solution**: The code now includes retry logic - check if retry succeeds
- If retry also fails, window may not be fully realized
- Try increasing delay before API calls

### Issue: SetWindowPos returns 0
**Symptom**: `WARNING: SetWindowPos returned 0`
**Solution**: This is usually not critical if error code is 0
- The important part is that SetWindowLongW succeeds
- SetWindowPos is just for forcing a redraw

## Check Window Style Manually

To verify window style flags are set:
```python
import ctypes

hwnd = window.winfo_id()  # Get window handle
GWL_EXSTYLE = -20
style = ctypes.windll.user32.GetWindowLongW(hwnd, GWL_EXSTYLE)

WS_EX_LAYERED = 0x00080000
WS_EX_TRANSPARENT = 0x00000020

has_layered = bool(style & WS_EX_LAYERED)
has_transparent = bool(style & WS_EX_TRANSPARENT)

print(f"Style: 0x{style:08X}")
print(f"WS_EX_LAYERED: {has_layered}")
print(f"WS_EX_TRANSPARENT: {has_transparent}")
```

## Enable More Verbose Logging

Set logging level to DEBUG in your code:
```python
logging.basicConfig(level=logging.DEBUG)
```

## Expected Log Output (Success)

```
============================================================
CLICK-THROUGH DEBUG: Starting click-through setup
============================================================
Window handle (HWND): 96405630 (0x5BF087E)
Constants: GWL_EXSTYLE=-20, WS_EX_LAYERED=0x00080000, WS_EX_TRANSPARENT=0x00000020
Current extended style: 0x00000004 (decimal: 4)
  - WS_EX_LAYERED: False
  - WS_EX_TRANSPARENT: False
New extended style: 0x000800A4 (decimal: 524452)
Calling SetWindowLongW...
SetWindowLongW returned: 4 (0x00000004)
GetLastError: 0
SetWindowLongW succeeded!
Verifying style was applied...
Verified extended style: 0x000800A4
  - WS_EX_LAYERED: True
  - WS_EX_TRANSPARENT: True
Forcing window redraw...
Calling SetWindowPos with SWP_FRAMECHANGED...
SetWindowPos returned: 0
Setting layered window attributes...
SetLayeredWindowAttributes returned: 1
Final verification...
Final extended style: 0x000800A4
  - WS_EX_LAYERED: True
  - WS_EX_TRANSPARENT: True
SUCCESS: Click-through enabled successfully!
Window should now allow clicks to pass through.
============================================================
```

## Key Success Indicators

1. Window handle is non-zero (e.g., 0x5BF087E)
2. SetWindowLongW returns non-zero OR GetLastError returns 0
3. Verified extended style shows both flags as True
4. SetLayeredWindowAttributes returns non-zero
5. Final verification shows both flags as True
6. Log ends with "SUCCESS: Click-through enabled successfully!"

## Troubleshooting Steps

1. **Verify Windows OS**: Click-through only works on Windows
2. **Check Python version**: Ensure ctypes is available (Python 2.5+)
3. **Run as administrator**: Some systems may require elevated privileges
4. **Check window creation**: Ensure window is visible and fully realized
5. **Increase delay**: If issues persist, increase time.sleep(0.1) to 0.2 or 0.5
6. **Check for window manager interference**: Some tools (DisplayFusion, etc.) may interfere
7. **Test with simple window**: Use test_overlay_api.py to isolate the issue
8. **Verify tkinter attributes**: Ensure -alpha and -topmost are set correctly

## Contact Points in Code

| Function | File | Lines | Purpose |
|----------|------|-------|---------|
| `create_overlay()` | gui/overlay_window.py | 25-75 | Creates overlay window |
| `_make_click_through()` | gui/overlay_window.py | 198-376 | Enables click-through |
| Test (automated) | test_overlay_api.py | - | Programmatic verification |
| Test (interactive) | test_overlay_clickthrough.py | - | Manual testing GUI |

## Windows API Reference

- [SetWindowLongW](https://docs.microsoft.com/en-us/windows/win32/api/winuser/nf-winuser-setwindowlongw)
- [GetWindowLongW](https://docs.microsoft.com/en-us/windows/win32/api/winuser/nf-winuser-getwindowlongw)
- [SetWindowPos](https://docs.microsoft.com/en-us/windows/win32/api/winuser/nf-winuser-setwindowpos)
- [SetLayeredWindowAttributes](https://docs.microsoft.com/en-us/windows/win32/api/winuser/nf-winuser-setlayeredwindowattributes)
- [Extended Window Styles](https://docs.microsoft.com/en-us/windows/win32/winmsg/extended-window-styles)
