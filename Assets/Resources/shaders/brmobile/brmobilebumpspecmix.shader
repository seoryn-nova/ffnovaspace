Shader "BRMobile/Building/2Map Mix" {
	Properties {
		[Header(Main map)] _Color ("Color(RGB) Shininess(A)", Vector) = (1,1,1,0.078125)
		_MainTex ("Base", 2D) = "white" {}
		_Bump ("Bump", 2D) = "bump" {}
		_Shininess ("Shininess", Range(0.03, 1)) = 0.078125
		_SpecularColor ("Specular Color (RGBA)", Vector) = (1,1,1,1)
		_Specular ("Specular", 2D) = "black" {}
		_SpecularIntensity ("Specular Intensity", Range(0, 10)) = 1
		[Space(10)] [Header(Secondary map)] _ColorB ("ColorB(RGB)", Vector) = (1,1,1,1)
		_MainTexB ("Base 2U+Tilling", 2D) = "white" {}
		[Space(10)] [Header(Mask)] _Mask ("Mask 2U", 2D) = "black" {}
		[Toggle] _SPECULAR_ENABLE ("Enable Specular", Float) = 0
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
	Fallback "BRMobile/Diffuse"
}