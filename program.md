# SKILL.md — Add a Toggleable STL Mesh Viewer to Labelme

## What you are building

Add a **display-only 3D STL viewer panel** to the **right side** of Labelme’s existing image labeling area.

This feature must:
- keep Labelme’s current labeling behavior unchanged
- auto-load a matching `.stl` file for the current image
- let the user show/hide the mesh viewer from the toolbar
- refresh automatically when the current image changes
- use **PyVistaQt / VTK**
- target **Linux only**

The mesh viewer is for reference only. It must not participate in annotation logic.

---

## Hard requirements

### Matching rule
- Image and mesh are in the **same directory**.
- Matching is by **same basename**.
- Mesh extension is **`.stl` only**.
- Example: `foo.png` ↔ `foo.stl`

### UI behavior
- Add a **right-side mesh panel** beside the existing image canvas.
- Use a **user-resizable splitter**.
- Mesh panel is **visible by default** on startup.
- Add a **toolbar toggle** to show/hide the panel.
- When hidden, the image side should take the full width.
- When shown again, restore previous splitter size if practical.

### Mesh viewer behavior
- Auto-load the matching mesh whenever the current image changes.
- If mesh is missing or invalid:
  - keep the panel visible
  - keep renderer blank
  - show a **temporary status bar warning**
  - do not interrupt image loading
- Viewer controls:
  - left drag = rotate
  - wheel = zoom
  - middle drag or right drag = pan
- Include a **Reset View** button **inside** the mesh panel.
- Try to **preserve the previous camera/view** when switching files.

### Scope
- Support **plain STL only**.
- No mesh editing.
- No mesh labeling.
- No 2D-to-3D picking/correspondence.
- No changes to Labelme annotation semantics, storage format, or existing shortcuts.

### Performance
- No need to add async loading, caching, or downsampling unless required for stability.
- Reuse the repo's existing main window, toolbar, layout, and file-loading flow.
- Keep changes **minimal, idiomatic, and localized**.

### Deliverables
- code changes
- minimal tests
- short summary of modified files
- dependency/setup notes if needed

---

## Do first

1. Inspect the local Labelme codebase.
2. Identify:
   - the main window class
   - where the central image/canvas widget is created
   - where toolbar actions are registered
   - where file/image switching happens
   - where status bar messages are shown
3. Find the narrowest integration points.
4. Reuse the existing app structure instead of inventing a parallel window.

---

## Do not do

- Do not rewrite Labelme’s main architecture.
- Do not replace the existing canvas.
- Do not change annotation data structures.
- Do not add image-click → mesh-point mapping.
- Do not add support for OBJ/PLY/GLB/etc.
- Do not add heavy end-to-end GUI tests unless the repo already uses them.
- Do not introduce unrelated rendering libraries.
- Do not use modal dialogs for missing mesh by default.
- DO not modify outside the main directory.

---

## Suggested implementation plan

### 1) Add a dedicated mesh viewer widget
Create a small dedicated widget/class, for example `MeshViewerWidget`, responsible only for mesh display.

It should own:
- the PyVistaQt/VTK render widget
- blank/empty state behavior
- mesh loading
- clear/reset behavior
- camera save/restore behavior
- a Reset View button inside the panel

Suggested methods:
- `load_mesh(mesh_path)`
- `clear_mesh()`
- `reset_view()`
- `get_camera_state()`
- `set_camera_state(state)`

Keep this class isolated from Labelme annotation logic.

### 2) Add the right-side panel with splitter layout
Wrap or refactor the existing central layout so that:
- the current image/canvas stays on the left
- the new mesh viewer panel is on the right
- both are placed in a horizontal splitter

Requirements:
- user-resizable
- visible by default
- can fully collapse/hide the right panel

### 3) Add a toolbar toggle action
Add a toolbar action to show/hide the mesh viewer.

Expected behavior:
- default = visible
- hide = mesh panel disappears and image area expands
- show = mesh panel returns, ideally with previous splitter size

### 4) Add a same-basename STL resolver
Add a small helper function for mapping image path to STL path.

Suggested contract:
- input: image path
- output: expected matching STL path

Keep this helper simple and easily unit-testable.

### 5) Hook mesh refresh into file switching
Find the existing image-loading / current-file-switch flow and hook mesh refresh there.

On each file change:
- resolve matching STL path
- if file exists: load it
- if file missing: clear viewer + temporary warning
- if load fails: clear viewer + temporary warning

Do not block the image-loading flow.

### 6) Preserve camera state where practical
Before replacing a mesh:
- capture the current camera state if a mesh is shown

After loading the new mesh:
- try to restore camera state
- if not viable, fall back to a sensible default view

`Reset View` must always restore a good default for the current mesh.

---

## Patch points to look for

Use the real repo names, not these placeholders, but search for code in these areas:

### Main window / app shell
Look for:
- the main application window class
- central widget setup
- layout/splitter creation
- toolbar action creation
- status bar access

### Image/file switching path
Look for methods that do things like:
- open image
- load file
- set current image
- next/previous file navigation
- refresh canvas after current file changes

This is where mesh refresh should be triggered.

### Test area
Look for:
- current unit test conventions
- Qt test helpers, if any
- where lightweight GUI integration tests live

---

## Detailed behavior spec

### When app starts
- mesh panel is visible
- panel is blank until an image is loaded

### When an image is loaded
- resolve matching STL from same directory + basename
- attempt to load it automatically

### When STL exists and loads successfully
- display it in the mesh panel
- preserve previous camera if practical

### When STL is missing
- keep panel visible
- clear renderer to blank state
- show temporary status bar warning
- continue normal image behavior

### When STL exists but load fails
- keep panel visible
- clear renderer to blank state
- show temporary status bar warning
- continue normal image behavior

### When user switches image
- mesh updates automatically using the same matching rule
- try to preserve previous camera/view

### When user hides panel
- remove right panel from visible layout width
- image area expands

### When user shows panel again
- restore panel
- restore previous splitter size if practical
- keep current mesh state or refresh if needed

### Reset View button
- lives inside mesh panel
- resets current mesh camera to a sensible default

---

## Error handling rules

### Missing file
Do not raise a blocking dialog.
Use temporary status bar messaging.
Renderer should remain blank.

### Bad STL / load failure
Do not crash.
Do not block image interaction.
Use temporary status bar messaging.
Renderer should remain blank.

### Temporary warnings
Use the app’s normal status bar message path if available.
Keep the warning temporary, not persistent.

---

## Testing requirements

Keep tests minimal and robust.

### Required tests

#### 1. Path resolver test
Verify same-basename STL resolution, for example:
- `/a/b/foo.png` → `/a/b/foo.stl`
- `/a/b/foo.jpg` → `/a/b/foo.stl`

#### 2. Missing mesh handling test
Verify that when the matching STL is absent:
- no crash occurs
- blank/clear behavior is used
- warning path is triggered

Mock rendering as needed.

#### 3. Toolbar toggle existence test
Verify the mesh panel toggle action is created and connected.

#### 4. File switch integration test
Verify that when current image/file changes, mesh refresh logic is invoked.

#### 5. No regression for image loading
Verify existing image-loading path still works normally.

### Testing style
- Prefer lightweight unit or shallow integration tests.
- Mock PyVistaQt / VTK where appropriate.
- Avoid brittle UI timing tests.

---

## Acceptance checklist

Do not mark the task done unless all are true:

- [ ] Mesh panel appears on the right side of the existing Labelme image area
- [ ] Layout is resizable via splitter
- [ ] Mesh panel is visible by default
- [ ] Toolbar toggle exists and works
- [ ] Hiding the panel gives width back to the image area
- [ ] Showing the panel restores it cleanly
- [ ] Opening an image auto-resolves same-basename `.stl`
- [ ] Switching images auto-refreshes the mesh
- [ ] Missing STL shows blank viewer + temporary status warning
- [ ] Invalid STL shows blank viewer + temporary status warning
- [ ] Mesh interaction supports rotate / zoom / pan
- [ ] Reset View button exists inside the mesh panel
- [ ] Existing Labelme labeling behavior is unchanged
- [ ] Minimal tests are included

---

## Output format expected from the coding agent

Return these sections:

### 1. Summary
Briefly explain what was added.

### 2. Modified files
List each changed file and what changed.

### 3. Notes
Mention any new dependency/setup requirement for PyVistaQt / VTK.

### 4. Tests
List added tests and what they cover.

### 5. Caveats
Mention any camera-state limitation or repo-specific tradeoff if applicable.

---

## Final instruction

Make the smallest clean integration that satisfies the requirements above. Favor localized, testable changes over broad refactors.
