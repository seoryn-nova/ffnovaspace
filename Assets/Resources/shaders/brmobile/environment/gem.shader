Shader "BRMobile/Environment/Gem" {
	Properties {
		[Enum(One, 1, SrcAlpha, 5)] _SrcAlpha ("Source", Float) = 1
		[Enum(OneMinusSrcAlpha, 10, Zero, 0)] _DstAlpha ("Dest", Float) = 0
		[Enum(Back, 2, Front, 1, Off, 0)] _CullMode ("Cull", Float) = 2
		[Enum(On, 1, Off, 0)] _ZWrite ("ZWrite", Float) = 1
		[Header(MainTex)] _MainColor ("TintColor", Vector) = (0.09,0.5,0.5,1)
		_MainTex ("MainTex", 2D) = "white" {}
		[Header(BackSpeedX  BackSpeedY BackStrength Alpha)] _Speed ("", Vector) = (0.8,-2,80,1)
		[Header(FlowTex)] _FlowColor ("FlowColor", Vector) = (0.47,0.22,0.51,1)
		_FlowTex ("Tex", 2D) = "white" {}
		[Header(FlowXSpeed  FlowYSpeed FlowStrength ShadowStrength)] _Flow ("", Vector) = (0.2,-0.3,10,0.8)
		_BumpMap ("Normalmap", 2D) = "bump" {}
		_RefColor ("RefColor", Vector) = (0.5,0,1,1)
		_SpecuColor ("SpecColor", Vector) = (0.58,0.85,1,1)
		[NoScaleOffset] _CubeTex ("Reflection", Cube) = "_Skybox" {}
		[Header(ReflecLevel  ReflecStrength  SpecRange  SpecStength)] _ReflParam ("", Vector) = (1,0.5,40,2)
		_FresnelColor ("FresnelColor", Vector) = (0.3,0.3,0.33,1)
		_EmissionColor ("EmissionColor", Vector) = (0.16,0.56,0.74,1)
		[Header(FresnelRange  FresnelStrength  Emission)] _FresnelParam ("", Vector) = (10,1,2.59,4)
		_LightParam ("FlowLight", Vector) = (0,0,0,1)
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

			struct Fragment_Stage_Input
			{
				float2 uv : TEXCOORD0;
			};

			float4 frag(Fragment_Stage_Input input) : SV_TARGET
			{
				return _MainTex.Sample(sampler_MainTex, input.uv.xy);
			}

			ENDHLSL
		}
	}
	Fallback "BRMobile/VertexLit"
}