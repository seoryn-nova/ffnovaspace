Shader "BRMobile/Fur" {
	Properties {
		_MainTex ("MainTex", 2D) = "white" {}
		_NormalTex ("NormalTex", 2D) = "white" {}
		_SpecMaskTex ("SpecMask", 2D) = "black" {}
		_FurMaskTex ("FurMask", 2D) = "white" {}
		_FurTex0 ("FurTex0", 2D) = "white" {}
		_FurTex1 ("FurTex1", 2D) = "white" {}
		_FurTex2 ("FurTex2", 2D) = "white" {}
		_FurTex3 ("FurTex3", 2D) = "white" {}
		_FurTex4 ("FurTex4", 2D) = "white" {}
		_FurTex5 ("FurTex5", 2D) = "white" {}
		_FurTex6 ("FurTex6", 2D) = "white" {}
		_FurTex7 ("FurTex7", 2D) = "white" {}
		_FurTex8 ("FurTex8", 2D) = "white" {}
		_FurTex9 ("FurTex9", 2D) = "white" {}
		_FurLength ("FurLength", Range(0, 0.1)) = 0.1
		_UVScale ("UVScale", Range(0, 20)) = 1
		_Ambientlight ("Ambient light", Range(0, 2)) = 1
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