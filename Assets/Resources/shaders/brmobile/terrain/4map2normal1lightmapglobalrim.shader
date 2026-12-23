Shader "BRMobile/Terrain/4Map2Normal1LightmapGlobalRim" {
	Properties {
		[Header(Debug)] _Debug ("", Vector) = (0,0,0,0)
		_DebugSpec ("Debug Spec", Vector) = (1,0,0,0)
		_DebugGray ("Debug Height", Vector) = (0,0,0,0)
		_SpecFrom1 ("Spec1 From", Vector) = (1,1,1,1)
		_SpecFrom2 ("Spec2 From", Vector) = (0,0,0,0)
		_SpecFrom3 ("Spec3 From", Vector) = (0,0,0,0)
		_SpecColor1 ("", Vector) = (1,1,1,1)
		_SpecColor2 ("", Vector) = (1,1,1,1)
		_SpecColor3 ("", Vector) = (1,1,1,1)
		_SpecColor4 ("", Vector) = (1,1,1,1)
		_AmbientColor1 ("", Vector) = (0.5,0.5,0.6,1)
		_AmbientColor2 ("", Vector) = (0.5,0.5,0.6,1)
		_AmbientColor3 ("", Vector) = (0.5,0.5,0.6,1)
		_AmbientColor4 ("", Vector) = (0.5,0.5,0.6,1)
		_GrayFrom1 ("Height1 From", Vector) = (1,1,1,1)
		_GrayFrom2 ("Height2 From", Vector) = (0,0,0,0)
		_GrayFrom3 ("Height3 From", Vector) = (0,0,0,0)
		_SoliColor ("", Vector) = (1,1,1,1)
		_SandColor ("", Vector) = (1,1,1,1)
		[Space(50)] [HideInInspector] _Color ("Main Color", Vector) = (1,1,1,1)
		[HideInInspector] _MainTex ("Texture", 2D) = "white" {}
		[Header(AllLayerControl)] _Tilling ("Tile(RGBA)", Vector) = (1,1,1,1)
		[Space(15)] _Gloss ("Gloss", Vector) = (1,1,1,1)
		_SpecPower ("Spec Power", Vector) = (1,1,1,1)
		_SpecLow ("Spec Map LowFactor", Vector) = (0.2,0,0.5,0.2)
		_SpecHigh ("Spec Map HighFactor", Vector) = (0.3,0.4,0.7,0.45)
		[Space(15)] _HeightLow ("Height Map LowFactor", Vector) = (0.2,0,0.5,0.2)
		_HeightHigh ("Height Map HighFactor", Vector) = (0.3,0.4,0.7,0.45)
		[Space(20)] [Header(FirstMapInfo)] [NoScaleOffset] _Splat0 ("Layer 0(R)", 2D) = "white" {}
		[NoScaleOffset] _Normal0 ("Layer 0 Normal", 2D) = "bump" {}
		[Space(20)] [Header(SecondMapInfo)] [NoScaleOffset] _Splat1 ("Layer 1(G)", 2D) = "white" {}
		[NoScaleOffset] _Normal1 ("Layer 1 Normal", 2D) = "bump" {}
		[Space(20)] [Header(ThirdMapInfo)] [NoScaleOffset] _Splat2 ("Layer 2(B)", 2D) = "white" {}
		[Space(20)] [Header(ForthMapInfo)] [NoScaleOffset] _Splat3 ("Layer 3(Invert)", 2D) = "white" {}
		[Space(20)] [Header(OtherInfo)] _Control ("Mask(RGB)", 2D) = "red" {}
		_LightMap ("LightMap", 2D) = "white" {}
		_SandRimTex ("Sand Rim Tex", 2D) = "" {}
		_BlendWeight ("Blend Weight", Range(0, 1)) = 0.8
		_WholeAmbientColor ("Whole Ambient Color", Vector) = (1,1,1,1)
		[NoScaleOffset] _WholeDiffuse ("Whole Diffuse", 2D) = "" {}
		[NoScaleOffset] _WholeNormal ("Whole Normal", 2D) = "bump" {}
		_FadeNearFar ("Fade Near Far", Vector) = (210,420,0,0)
		_ShadowBlob ("ShadowBlob", 2D) = "white" {}
	}
	//DummyShaderTextExporter
	SubShader{
		Tags { "RenderType"="Opaque" }
		LOD 200

		Pass
		{
			HLSLPROGRAM
			#pragma vertex vert
			#pragma fragment frag

			float4x4 unity_ObjectToWorld;
			float4x4 unity_MatrixVP;
			float4 _MainTex_ST;

			struct Vertex_Stage_Input
			{
				float4 pos : POSITION;
				float2 uv : TEXCOORD0;
			};

			struct Vertex_Stage_Output
			{
				float2 uv : TEXCOORD0;
				float4 pos : SV_POSITION;
			};

			Vertex_Stage_Output vert(Vertex_Stage_Input input)
			{
				Vertex_Stage_Output output;
				output.uv = (input.uv.xy * _MainTex_ST.xy) + _MainTex_ST.zw;
				output.pos = mul(unity_MatrixVP, mul(unity_ObjectToWorld, input.pos));
				return output;
			}

			Texture2D<float4> _MainTex;
			SamplerState sampler_MainTex;
			float4 _Color;

			struct Fragment_Stage_Input
			{
				float2 uv : TEXCOORD0;
			};

			float4 frag(Fragment_Stage_Input input) : SV_TARGET
			{
				return _MainTex.Sample(sampler_MainTex, input.uv.xy) * _Color;
			}

			ENDHLSL
		}
	}
	//CustomEditor "Terrain_4Map2Normal1LightmapGlobalRimGUI"
}