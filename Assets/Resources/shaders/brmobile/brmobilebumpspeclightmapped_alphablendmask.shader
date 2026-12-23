Shader "BRMobile/Bumped Specular_AlphaBlendMask (Lightmapped)" {
	Properties {
		[Header(Render State)] [Enum(UnityEngine.Rendering.CullMode)] _Cull ("Cull Mode", Float) = 2
		[Enum(Off,0,On,1)] _ZWrite ("ZWrite", Float) = 1
		[Enum(One,1,SrcAlpha,5)] _SourceBlend ("Source Blend Mode", Float) = 1
		[Enum(Zero,0,One,1,OneMinusSrcAlpha,10)] _DestBlend ("Dest Blend Mode", Float) = 0
		[Space(20)] _MainTex ("Base (RGB)", 2D) = "white" {}
		_MaskTex ("Mask(R)", 2D) = "white" {}
		_MainColor ("Base Color (RGBA)", Vector) = (0.5,0.5,0.5,0.5)
		_BumpMap ("Normalmap", 2D) = "bump" {}
		_Shininess ("Shininess", Range(0.03, 1)) = 0.078125
		_SpecularColor ("Specular Color (RGBA)", Vector) = (1,1,1,1)
		_SpecularMask ("Specular Mask(R) ShininessMask(G)", 2D) = "white" {}
		_SpecularIntensity ("Specular Intensity", Range(0, 10)) = 1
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
}