Shader "Hidden/BRMobile/ArtVFX/Distort_Clip 1" {
	Properties {
		[Enum(UnityEngine.Rendering.CullMode)] _Cull ("Cull Mode", Float) = 2
		_Color ("Color", Vector) = (1,1,1,0)
		_Scale ("Intensity", Float) = 1
		_DistortTex ("Distort Tex(RG)", 2D) = "black" {}
		_DistortParams ("XY:Speed, ZW:Strength", Vector) = (1,0,1,0)
		_NoiseTex ("Noise Tex(RG)", 2D) = "black" {}
		_NoiseTexParams ("XY:Speed ZW:Strength", Vector) = (0,0,0,0)
		_MaskTex ("MaskTex", 2D) = "white" {}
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

			struct Vertex_Stage_Input
			{
				float4 pos : POSITION;
			};

			struct Vertex_Stage_Output
			{
				float4 pos : SV_POSITION;
			};

			Vertex_Stage_Output vert(Vertex_Stage_Input input)
			{
				Vertex_Stage_Output output;
				output.pos = mul(unity_MatrixVP, mul(unity_ObjectToWorld, input.pos));
				return output;
			}

			float4 _Color;

			float4 frag(Vertex_Stage_Output input) : SV_TARGET
			{
				return _Color; // RGBA
			}

			ENDHLSL
		}
	}
}