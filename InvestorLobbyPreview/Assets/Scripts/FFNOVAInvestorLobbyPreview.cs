using UnityEngine;

/// <summary>
/// Isolated investor lobby shell. It deliberately does not call the original
/// Free Fire or Garena services; all buttons disclose what is not connected.
/// </summary>
public sealed class FFNOVAInvestorLobbyPreview : MonoBehaviour
{
    private const string RootName = "FFNOVA_INVESTOR_LOBBY_PREVIEW";
    private static bool bootstrapped;
    private Transform avatar;
    private bool showNotice;
    private string notice = "";
    private float noticeUntil;
    private float lastPointerX;
    private bool dragging;
    private int selectedMode;
    private int selectedTab;
    private GUIStyle title;
    private GUIStyle subtitle;
    private GUIStyle small;
    private GUIStyle button;
    private GUIStyle selectedButton;
    private GUIStyle primaryButton;
    private GUIStyle body;
    private GUIStyle smallCenter;
    private GUIStyle noticeStyle;
    private int styleWidth;
    private int styleHeight;

    [RuntimeInitializeOnLoadMethod(RuntimeInitializeLoadType.AfterSceneLoad)]
    private static void StartPreview()
    {
        if (bootstrapped || GameObject.Find(RootName) != null) return;
        bootstrapped = true;
        new GameObject(RootName).AddComponent<FFNOVAInvestorLobbyPreview>();
    }

    private void Awake()
    {
        gameObject.name = RootName;
        Application.targetFrameRate = 60;
        Screen.sleepTimeout = SleepTimeout.NeverSleep;
        Screen.orientation = ScreenOrientation.LandscapeLeft;
        BuildEnvironment();
        BuildCharacter();
    }

    private void OnDestroy()
    {
        bootstrapped = false;
    }

    private void BuildEnvironment()
    {
        RenderSettings.ambientMode = UnityEngine.Rendering.AmbientMode.Trilight;
        RenderSettings.ambientSkyColor = new Color(0.20f, 0.23f, 0.30f);
        RenderSettings.ambientEquatorColor = new Color(0.08f, 0.09f, 0.12f);
        RenderSettings.ambientGroundColor = new Color(0.025f, 0.03f, 0.04f);
        RenderSettings.fog = true;
        RenderSettings.fogColor = new Color(0.035f, 0.045f, 0.065f);
        RenderSettings.fogMode = FogMode.ExponentialSquared;
        RenderSettings.fogDensity = 0.012f;

        Camera[] oldCameras = FindObjectsOfType<Camera>();
        for (int i = 0; i < oldCameras.Length; i++) oldCameras[i].enabled = false;

        GameObject cameraObject = new GameObject("FFNOVA Preview Camera");
        Camera camera = cameraObject.AddComponent<Camera>();
        camera.tag = "MainCamera";
        camera.clearFlags = CameraClearFlags.SolidColor;
        camera.backgroundColor = new Color(0.018f, 0.025f, 0.04f);
        camera.fieldOfView = 34f;
        camera.nearClipPlane = 0.1f;
        camera.farClipPlane = 100f;
        cameraObject.transform.position = new Vector3(0f, 2.6f, 8.6f);
        cameraObject.transform.LookAt(new Vector3(0f, 1.35f, 0f));

        GameObject keyObject = new GameObject("FFNOVA Preview Key Light");
        Light key = keyObject.AddComponent<Light>();
        key.type = LightType.Directional;
        key.intensity = 1.15f;
        key.color = new Color(1f, 0.91f, 0.76f);
        keyObject.transform.rotation = Quaternion.Euler(38f, -28f, 0f);

        GameObject fillObject = new GameObject("FFNOVA Preview Fill Light");
        Light fill = fillObject.AddComponent<Light>();
        fill.type = LightType.Point;
        fill.intensity = 2.2f;
        fill.range = 10f;
        fill.color = new Color(0.18f, 0.48f, 0.82f);
        fillObject.transform.position = new Vector3(-3.4f, 3f, 1.5f);

        Material floor = Mat(new Color(0.035f, 0.045f, 0.06f), 0.45f, 0.65f);
        Material platform = Mat(new Color(0.07f, 0.08f, 0.10f), 0.72f, 0.82f);
        Material gold = Mat(new Color(0.93f, 0.62f, 0.12f), 0.6f, 0.75f);
        Material blue = Mat(new Color(0.06f, 0.28f, 0.50f), 0.55f, 0.72f);

        Primitive(PrimitiveType.Plane, "Lobby Floor", new Vector3(0f, -0.12f, 0f),
            new Vector3(8f, 1f, 8f), floor);
        Primitive(PrimitiveType.Cylinder, "Character Platform", new Vector3(0f, -0.02f, 0f),
            new Vector3(2.25f, 0.11f, 2.25f), platform);
        Primitive(PrimitiveType.Cylinder, "Gold Platform Ring", new Vector3(0f, 0.095f, 0f),
            new Vector3(2.16f, 0.018f, 2.16f), gold);
        Primitive(PrimitiveType.Cylinder, "Inner Platform", new Vector3(0f, 0.12f, 0f),
            new Vector3(1.96f, 0.035f, 1.96f), platform);

        Primitive(PrimitiveType.Cube, "Left Architecture", new Vector3(-4f, 2f, -1.5f),
            new Vector3(0.22f, 4.5f, 3.5f), blue);
        Primitive(PrimitiveType.Cube, "Right Architecture", new Vector3(4f, 2f, -2f),
            new Vector3(0.22f, 4.5f, 4f), blue);
        Primitive(PrimitiveType.Cube, "Rear Wall", new Vector3(0f, 2.5f, -4f),
            new Vector3(8.2f, 5.4f, 0.25f), platform);

        for (int i = 0; i < 5; i++)
        {
            float x = -3f + i * 1.5f;
            Primitive(PrimitiveType.Cube, "Rear Gold Accent " + i,
                new Vector3(x, 2f + (i % 2) * 0.35f, -3.82f),
                new Vector3(0.035f, 2.5f, 0.03f), gold);
        }

        GameObject accentObject = new GameObject("Rear Blue Accent Light");
        Light accent = accentObject.AddComponent<Light>();
        accent.type = LightType.Spot;
        accent.color = new Color(0.12f, 0.42f, 0.95f);
        accent.intensity = 4f;
        accent.range = 12f;
        accent.spotAngle = 68f;
        accentObject.transform.position = new Vector3(0f, 4.2f, -2.4f);
        accentObject.transform.rotation = Quaternion.Euler(25f, 0f, 0f);
    }

    private void BuildCharacter()
    {
        avatar = new GameObject("FFNOVA Preview Character").transform;
        avatar.position = new Vector3(0f, 0.13f, 0f);

        Material armor = Mat(new Color(0.055f, 0.065f, 0.078f), 0.5f, 0.7f);
        Material red = Mat(new Color(0.82f, 0.18f, 0.14f), 0.35f, 0.62f);
        Material gold = Mat(new Color(0.95f, 0.62f, 0.12f), 0.65f, 0.82f);
        Material fabric = Mat(new Color(0.16f, 0.18f, 0.21f), 0.1f, 0.4f);
        Material visor = Mat(new Color(0.08f, 0.38f, 0.58f), 0.72f, 0.92f);

        Part(PrimitiveType.Capsule, "Torso", new Vector3(0f, 1.33f, 0f), new Vector3(0.46f, 0.48f, 0.28f), armor);
        Part(PrimitiveType.Sphere, "Helmet", new Vector3(0f, 2.06f, 0.015f), new Vector3(0.31f, 0.34f, 0.30f), armor);
        Part(PrimitiveType.Cube, "Visor", new Vector3(0f, 2.075f, 0.265f), new Vector3(0.34f, 0.105f, 0.045f), visor);
        Part(PrimitiveType.Cube, "Chest Plate", new Vector3(0f, 1.49f, 0.255f), new Vector3(0.35f, 0.23f, 0.045f), red);
        Part(PrimitiveType.Cube, "Chest Emblem", new Vector3(0f, 1.49f, 0.286f), new Vector3(0.16f, 0.045f, 0.018f), gold);
        Part(PrimitiveType.Cube, "Belt", new Vector3(0f, 0.98f, 0.01f), new Vector3(0.45f, 0.09f, 0.29f), gold);
        Part(PrimitiveType.Capsule, "Left Leg", new Vector3(-0.14f, 0.52f, 0f), new Vector3(0.15f, 0.38f, 0.16f), fabric);
        Part(PrimitiveType.Capsule, "Right Leg", new Vector3(0.14f, 0.52f, 0f), new Vector3(0.15f, 0.38f, 0.16f), fabric);
        Part(PrimitiveType.Cube, "Left Boot", new Vector3(-0.14f, 0.15f, 0.08f), new Vector3(0.22f, 0.16f, 0.34f), armor);
        Part(PrimitiveType.Cube, "Right Boot", new Vector3(0.14f, 0.15f, 0.08f), new Vector3(0.22f, 0.16f, 0.34f), armor);
        Limb("Left Arm", new Vector3(-0.25f, 1.62f, 0f), new Vector3(-0.48f, 1.04f, 0.18f), 0.12f, armor);
        Limb("Right Arm", new Vector3(0.25f, 1.62f, 0f), new Vector3(0.52f, 1.13f, 0.2f), 0.12f, armor);
        Part(PrimitiveType.Sphere, "Left Shoulder", new Vector3(-0.31f, 1.62f, 0.02f), new Vector3(0.18f, 0.19f, 0.18f), red);
        Part(PrimitiveType.Sphere, "Right Shoulder", new Vector3(0.31f, 1.62f, 0.02f), new Vector3(0.18f, 0.19f, 0.18f), red);
        Part(PrimitiveType.Cube, "Backpack", new Vector3(0f, 1.38f, -0.26f), new Vector3(0.36f, 0.52f, 0.18f), fabric);
        Part(PrimitiveType.Cube, "Preview Rifle", new Vector3(0.53f, 1.08f, 0.36f),
            new Vector3(0.12f, 0.12f, 0.72f), armor).transform.localRotation = Quaternion.Euler(0f, -12f, 65f);
    }

    private GameObject Part(PrimitiveType type, string name, Vector3 pos, Vector3 scale, Material material)
    {
        GameObject part = GameObject.CreatePrimitive(type);
        part.name = name;
        part.transform.SetParent(avatar, false);
        part.transform.localPosition = pos;
        part.transform.localScale = scale;
        SetMat(part, material);
        RemoveCollider(part);
        return part;
    }

    private void Limb(string name, Vector3 start, Vector3 end, float radius, Material material)
    {
        Vector3 direction = end - start;
        GameObject limb = Part(PrimitiveType.Capsule, name, (start + end) * 0.5f,
            new Vector3(radius, direction.magnitude * 0.5f, radius), material);
        limb.transform.localRotation = Quaternion.FromToRotation(Vector3.up, direction.normalized);
    }

    private static GameObject Primitive(PrimitiveType type, string name, Vector3 position, Vector3 scale, Material material)
    {
        GameObject item = GameObject.CreatePrimitive(type);
        item.name = name;
        item.transform.position = position;
        item.transform.localScale = scale;
        SetMat(item, material);
        RemoveCollider(item);
        return item;
    }

    private static Material Mat(Color color, float metallic, float smoothness)
    {
        Shader shader = Shader.Find("Standard");
        if (shader == null) shader = Shader.Find("Diffuse");
        Material material = new Material(shader);
        material.color = color;
        if (material.HasProperty("_Metallic")) material.SetFloat("_Metallic", metallic);
        if (material.HasProperty("_Glossiness")) material.SetFloat("_Glossiness", smoothness);
        return material;
    }

    private static void SetMat(GameObject item, Material material)
    {
        Renderer renderer = item.GetComponent<Renderer>();
        if (renderer != null) renderer.sharedMaterial = material;
    }

    private static void RemoveCollider(GameObject item)
    {
        Collider collider = item.GetComponent<Collider>();
        if (collider != null) Destroy(collider);
    }

    private void Update()
    {
        if (avatar != null) avatar.Rotate(Vector3.up, 8f * Time.deltaTime, Space.World);

        if (Input.touchCount > 0)
        {
            Touch touch = Input.GetTouch(0);
            if (touch.phase == TouchPhase.Began) { dragging = true; lastPointerX = touch.position.x; }
            else if (dragging && touch.phase == TouchPhase.Moved) RotateAvatar(touch.position.x);
            else if (touch.phase == TouchPhase.Ended || touch.phase == TouchPhase.Canceled) dragging = false;
        }
        else if (Input.GetMouseButtonDown(0)) { dragging = true; lastPointerX = Input.mousePosition.x; }
        else if (dragging && Input.GetMouseButton(0)) RotateAvatar(Input.mousePosition.x);
        else if (Input.GetMouseButtonUp(0)) dragging = false;

        if (showNotice && Time.unscaledTime > noticeUntil) showNotice = false;
    }

    private void RotateAvatar(float pointerX)
    {
        if (avatar == null) return;
        float delta = pointerX - lastPointerX;
        lastPointerX = pointerX;
        avatar.Rotate(Vector3.up, delta * 0.16f, Space.World);
    }

    private void OnGUI()
    {
        EnsureStyles();
        float w = Screen.width;
        float h = Screen.height;
        float s = Mathf.Clamp(Mathf.Min(w / 1280f, h / 720f), 0.72f, 1.5f);
        float m = 22f * s;

        Rect top = new Rect(0f, 0f, w, 72f * s);
        Draw(top, new Color(0.018f, 0.022f, 0.03f, 0.94f));
        Draw(new Rect(0f, 72f * s, w, 2f * s), new Color(0.93f, 0.62f, 0.12f, 0.95f));
        GUI.Label(new Rect(m, 8f * s, 270f * s, 36f * s), "FFNOVA", title);
        GUI.Label(new Rect(m + 2f * s, 43f * s, 400f * s, 18f * s),
            "FREE FIRE 1.62.2 REFERENCE  /  LOBBY PREVIEW", subtitle);
        Rect badge = new Rect(w - 270f * s - m, 18f * s, 270f * s, 36f * s);
        Draw(badge, new Color(0.17f, 0.105f, 0.035f, 0.95f));
        GUI.Label(badge, "INVESTOR BUILD  •  LOCAL PREVIEW", smallCenter);

        Rect profile = new Rect(m, 100f * s, 226f * s, 100f * s);
        Draw(profile, new Color(0.025f, 0.03f, 0.042f, 0.86f));
        GUI.Label(new Rect(profile.x + 14f * s, profile.y + 10f * s, 190f * s, 25f * s), "GUEST PROFILE", subtitle);
        GUI.Label(new Rect(profile.x + 14f * s, profile.y + 39f * s, 190f * s, 30f * s), "PLAYER 0001", body);
        GUI.Label(new Rect(profile.x + 14f * s, profile.y + 70f * s, 200f * s, 20f * s), "LEVEL 1  •  DEMO ACCOUNT", small);

        Rect status = new Rect(w - 236f * s - m, 112f * s, 236f * s, 154f * s);
        Draw(status, new Color(0.025f, 0.03f, 0.042f, 0.84f));
        GUI.Label(new Rect(status.x + 14f * s, status.y + 10f * s, 210f * s, 25f * s), "LOBBY STATUS", subtitle);
        GUI.Label(new Rect(status.x + 14f * s, status.y + 42f * s, 210f * s, 20f * s), "CLIENT  INITIALIZED", small);
        GUI.Label(new Rect(status.x + 14f * s, status.y + 68f * s, 210f * s, 20f * s), "ACCOUNT  LOCAL", small);
        GUI.Label(new Rect(status.x + 14f * s, status.y + 94f * s, 210f * s, 20f * s), "MATCHMAKING  OFF", small);
        GUI.Label(new Rect(status.x + 14f * s, status.y + 120f * s, 210f * s, 20f * s), "BUILD  0.1.0-PREVIEW", small);

        float panelY = h - 126f * s;
        Draw(new Rect(0f, panelY, w, 126f * s), new Color(0.018f, 0.022f, 0.03f, 0.95f));
        string[] tabs = { "LOBBY", "CHARACTER", "WEAPONS", "COLLECTION" };
        float x = m;
        for (int i = 0; i < tabs.Length; i++)
        {
            Rect r = new Rect(x, panelY + 12f * s, 150f * s, 38f * s);
            if (GUI.Button(r, tabs[i], i == selectedTab ? selectedButton : button))
            {
                selectedTab = i;
                if (i != 0) Notice(tabs[i] + " PANEL IS NOT PART OF THIS LOBBY BOOT DEMO.");
            }
            x += 160f * s;
        }

        string[] modes = { "CLASH SQUAD", "BATTLE ROYALE", "TRAINING" };
        x = m;
        for (int i = 0; i < modes.Length; i++)
        {
            Rect r = new Rect(x, panelY + 60f * s, 150f * s, 34f * s);
            if (GUI.Button(r, modes[i], i == selectedMode ? selectedButton : button)) selectedMode = i;
            x += 160f * s;
        }

        Rect enter = new Rect(w - 246f * s - m, panelY + 18f * s, 246f * s, 68f * s);
        if (GUI.Button(enter, "ENTER " + modes[selectedMode], primaryButton))
            Notice("MATCHMAKING IS NOT CONNECTED IN THIS PREVIEW BUILD.");

        GUI.Label(new Rect(m, h - 20f * s, w - 2f * m, 16f * s),
            "LOCAL LOBBY SHELL  |  NO GARENA LOGIN  |  NO LIVE MATCH SERVER", small);

        if (showNotice)
        {
            Rect note = new Rect(w * 0.2f, h * 0.41f, w * 0.6f, 96f * s);
            Draw(note, new Color(0.018f, 0.022f, 0.03f, 0.97f));
            GUI.Label(new Rect(note.x + 16f * s, note.y + 12f * s, note.width - 32f * s, note.height - 24f * s),
                notice, noticeStyle);
        }
    }

    private void Notice(string message)
    {
        notice = message;
        showNotice = true;
        noticeUntil = Time.unscaledTime + 3.2f;
    }

    private void EnsureStyles()
    {
        if (title != null && styleWidth == Screen.width && styleHeight == Screen.height) return;
        styleWidth = Screen.width;
        styleHeight = Screen.height;
        float s = Mathf.Clamp(Mathf.Min(Screen.width / 1280f, Screen.height / 720f), 0.72f, 1.5f);
        title = Style(30, new Color(0.96f, 0.72f, 0.24f), 1, 3, s);
        subtitle = Style(13, new Color(0.77f, 0.81f, 0.87f), 1, 3, s);
        body = Style(18, Color.white, 1, 3, s);
        small = Style(10, new Color(0.69f, 0.74f, 0.82f), 0, 3, s);
        smallCenter = Style(10, new Color(1f, 0.82f, 0.48f), 1, 4, s);
        button = ButtonStyle(12, new Color(0.80f, 0.84f, 0.90f), new Color(0.08f, 0.10f, 0.13f), s);
        selectedButton = ButtonStyle(12, new Color(1f, 0.78f, 0.30f), new Color(0.20f, 0.13f, 0.045f), s);
        primaryButton = ButtonStyle(16, new Color(0.06f, 0.045f, 0.02f), new Color(0.95f, 0.67f, 0.18f), s);
        noticeStyle = Style(15, Color.white, 1, 4, s);
        noticeStyle.wordWrap = true;
    }

    private static GUIStyle Style(int size, Color color, int weight, int align, float scale)
    {
        GUIStyle style = new GUIStyle(GUI.skin.label);
        style.fontSize = Mathf.RoundToInt(size * scale);
        SetEnumProperty(style, "fontStyle", weight);
        style.normal.textColor = color;
        SetEnumProperty(style, "alignment", align);
        style.clipping = TextClipping.Clip;
        return style;
    }

    private static GUIStyle ButtonStyle(int size, Color textColor, Color baseColor, float scale)
    {
        GUIStyle style = new GUIStyle(GUI.skin.button);
        style.fontSize = Mathf.RoundToInt(size * scale);
        SetEnumProperty(style, "fontStyle", 1);
        SetEnumProperty(style, "alignment", 4);
        style.normal.textColor = textColor;
        style.hover.textColor = Color.white;
        style.active.textColor = Color.white;
        style.normal.background = Solid(baseColor);
        style.hover.background = Solid(new Color(baseColor.r + 0.06f, baseColor.g + 0.06f, baseColor.b + 0.06f, 1f));
        style.active.background = Solid(new Color(0.45f, 0.30f, 0.10f, 1f));
        style.border = new RectOffset(8, 8, 6, 6);
        return style;
    }

    private static void SetEnumProperty(GUIStyle style, string propertyName, int value)
    {
        try
        {
            System.Reflection.PropertyInfo property = typeof(GUIStyle).GetProperty(propertyName);
            if (property == null || !property.PropertyType.IsEnum) return;
            object enumValue = System.Enum.ToObject(property.PropertyType, value);
            property.SetValue(style, enumValue, null);
        }
        catch (System.Exception)
        {
            // Keep the default Unity GUI skin setting if a version-specific style
            // enum property is not exposed by this editor/player build.
        }
    }

    private static Texture2D Solid(Color color)
    {
        Texture2D texture = new Texture2D(1, 1, TextureFormat.RGBA32, false);
        texture.SetPixel(0, 0, color);
        texture.Apply(false, true);
        return texture;
    }

    private static void Draw(Rect rect, Color color)
    {
        Color previous = GUI.color;
        GUI.color = color;
        GUI.DrawTexture(rect, Texture2D.whiteTexture);
        GUI.color = previous;
    }
}
