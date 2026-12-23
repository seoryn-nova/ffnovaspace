Shader "BRMobile/ArtVFXObject/Effect_SpecularPanU" {
	Properties {
		_Color ("Main Color", Vector) = (1,1,1,1)
		_SpecColor ("Specular Color", Vector) = (0.5,0.5,0.5,1)
		_Shininess ("Shininess", Range(0.01, 1)) = 0.078125
		_ReflectColor ("Reflection Color", Vector) = (1,1,1,0.5)
		_MainTex ("Base_01 (RGB)", 2D) = "white" {}
		_GlossTex ("Gloass Map", 2D) = "white" {}
		_Cube ("Reflection Cubemap", Cube) = "" {}
		_BumpMap ("Normalmap", 2D) = "bump" {}
		_Emission_Tex ("Emission_Tex", 2D) = "black" {}
		_Emission_Tex_Instensity ("Emission_Tex_Instensity", Float) = 1
		_Emission_Tex_Color ("Emission_Tex_Color", Vector) = (0.5,0.5,0.5,1)
		_Emission_Tex_UVAngle ("Emission_Tex_UVAngle", Float) = 0
		_Emission_Tex_PanV ("Emission_Tex_PanV", Float) = 0
		_Dis_Emission_Tex ("Dis_Emission_Tex", 2D) = "white" {}
		_Dis_Emission_Tex_Power ("Dis_Emission_Tex_Power", Float) = 0
		_Dis_Emission_Tex_PanV ("Dis_Emission_Tex_PanV", Float) = 0
		_Mask_Tex ("Mask_Tex", 2D) = "white" {}
		_CustomAmbient ("Custom Ambient", Vector) = (0.5,0.5,0.5,1)
		[MaterialToggle(SECOND_UV_ON)] _SecondUV ("Use Second UV", Float) = 0
		[MaterialToggle(SHADOW_COLLECT_ON)] _ShadowCollector ("Use Shadow Collector", Float) = 0
		[HideInInspector] _CharaSpectatorColor ("SpectatorColor", Vector) = (0,0,0,0)
		[HideInInspector] _StencilComp ("StencilComparison", Float) = 1
		[HideInInspector] _StencilOp ("StencilOperation", Float) = 0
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
	Fallback "BRMobile/ArtVFXObject/Effect_DiffusePanU"
}