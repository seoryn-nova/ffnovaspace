Shader "BRMobile/Particle/AlphaBlend" {
	Properties {
		_TintColor ("Tint Color", Vector) = (0.5,0.5,0.5,1)
		_MainTex ("Particle Texture", 2D) = "white" {}
		_CutOff ("Cut off", Float) = 0.5
		_FadeFactor ("Fade Factor", Float) = 1
		_ZTestMode ("ZTestMode", Float) = 4
		[Enum(Zero,0,SrcAlpha,5,One,1,OneMinusSrcAlpha,10)] _AlphaSrc ("AlphaBlendSrc", Float) = 5
		[Enum(Zero,0,SrcAlpha,5,One,1,OneMinusSrcAlpha,10)] _AlphaDst ("AlphaBlendDst", Float) = 10
		[Enum(All,15,RGB,14)] _ColorMask ("ColorMask", Float) = 15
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
	//CustomEditor "SGameParticleMaterialEditor"
}