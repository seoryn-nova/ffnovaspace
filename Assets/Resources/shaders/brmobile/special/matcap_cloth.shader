Shader "BRMobile/MatCap/MatCap_Cloth" {
	Properties {
		[Header(Render State)] [Enum(UnityEngine.Rendering.CullMode)] _Cull ("Cull Mode", Float) = 2
		[Enum(Off, 0, On, 1)] _ZWrite2 ("ZWrite", Float) = 1
		[Enum(SrcAlpha, 5, One, 1, OneMinusSrcAlpha, 10)] _SourceAlpha ("Source", Float) = 1
		[Enum(Zero, 0, SrcAlpha, 5, One, 1, OneMinusSrcAlpha, 10)] _DestAlpha ("Dest", Float) = 0
		[Header(Main Light Model)] _MainTex ("Base (RGB)", 2D) = "white" {}
		_Normalmap ("Normal Map", 2D) = "bump" {}
		_MatCapColor ("MatCap Color(A-Alpha)", Vector) = (1,1,1,1)
		_MatCap ("MatCap (RGB)", 2D) = "white" {}
		_MaskMap ("MaskMap(R-ExposeMask ,G-AO,B-lerpMask)", 2D) = "white" {}
		[Header(Cloth Light Model)] _DiffIntensity ("Diffuse Intensity", Range(0, 5)) = 1
		_SpecularmapGlossA ("Specular map(Gloss A)", 2D) = "white" {}
		_RimColor ("Rim Color", Vector) = (1,1,1,1)
		_RimPower ("Rim Power", Range(-20, 20)) = 4
		[HideInInspector] _AlphaMask ("Alpha Mask", Float) = 1
		[HideInInspector] _CharaSpectatorColor ("SpectatorColor", Vector) = (0,0,0,0)
		[HideInInspector] _StencilComp ("StencilComparison", Float) = 6
		[HideInInspector] _StencilOp ("StencilOperation", Float) = 2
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