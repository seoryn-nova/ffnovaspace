Shader "BRMobile/ArtVFX/Effect_Dissolve_Fire" {
	Properties {
		[Enum(UnityEngine.Rendering.CullMode)] _Cull ("Cull Mode", Float) = 0
		[Enum(Off,0,On,1)] _ZWrite ("ZWrite", Float) = 0
		[Enum(One,1,SrcAlpha,5)] _SourceBlend ("Source Blend Mode", Float) = 5
		[Enum(Zero,0,One,1,OneMinusSrcAlpha,10)] _DestBlend ("Dest Blend Mode", Float) = 10
		_MainTex ("MainTex", 2D) = "white" {}
		_DiffuseColor3 ("DiffuseColor", Vector) = (1,1,1,1)
		_dissolveamount ("Dissolve amount", Range(0, 1)) = 0
		_Insten ("mainI(X)+DissolveI(Y)+DissolveS(Z)", Vector) = (1,1,1,1)
		_dissolveRamp ("DissolveRamp", 2D) = "white" {}
		_MaskTexture ("MaskTexture", 2D) = "white" {}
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