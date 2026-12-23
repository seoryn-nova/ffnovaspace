Shader "BRMobile/ArtVFX/Effect_Dissolve_Ice" {
	Properties {
		[Header(Render State)] [Enum(UnityEngine.Rendering.CullMode)] _Cull ("Cull Mode", Float) = 2
		[Enum(Off,0,On,1)] _ZWrite ("ZWrite", Float) = 1
		[Enum(SrcAlpha,5,One,1,OneMinusDstColor,10)] _SourceAlpha ("Source", Float) = 1
		[Enum(Zero, 0, SrcColor,5,One,1,OneMinusSrcAlpha,10)] _DestAlpha ("Dest", Float) = 0
		[Space(20)] _Color ("Color", Vector) = (1,1,1,1)
		_MainTex ("Albedo (RGB)", 2D) = "white" {}
		_Fade ("Fade", Range(0, 1)) = 1
		_Dissolveamount ("Dissolve amount", Range(0, 1)) = 0
		_MaskTexture ("Dissolve MaskTexture", 2D) = "white" {}
		_Normalmap ("Normal Map", 2D) = "bump" {}
		_MatCap ("MatCap (RGB)", 2D) = "white" {}
		_ThicknessTex ("Thickness(R)，OCC（G）", 2D) = "white" {}
		_fLTAmbient ("Ambient", Vector) = (0,0,0,1)
		_IceColorBackground ("Ice Color Background", Vector) = (1,1,1,1)
		_IceColorBackItensity ("Ice Color Background Intensity", Range(0, 5)) = 1
		[VectorSliderField(Distortion,0,2, Power,0,50, Scale,0,10,Attentuation,0,10,120,4)] _SSSParam ("SSSParam", Vector) = (0,1,1,1)
		[VectorSliderField(IceBlend,0,1, IceDepth,0,0.2, BackGroundIceBlend,0,1,reserved,0,1,120,4)] _IceParam ("IceParam", Vector) = (0.6,0.057,0.6,0)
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
}