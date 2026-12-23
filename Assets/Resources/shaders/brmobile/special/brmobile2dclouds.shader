Shader "BRMobile/Special/2DClouds" {
	Properties {
		_CloudColor ("Color", Vector) = (1,1,1,0.5)
		_Density ("Density", Range(0, 2)) = 0.2
		_Speed ("Speed", Range(-1, 1)) = 0.1
		_ScatterMap0 ("Scatter Map 1", 2D) = "white" {}
		_ScatterMap1 ("Scatter Map 2", 2D) = "white" {}
		_DensityMap ("Density Map", 2D) = "white" {}
		_TextureMap ("Texture Map", 2D) = "white" {}
	}
	//DummyShaderTextExporter
	SubShader{
		Tags { "RenderType" = "Opaque" }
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

			float4 frag(Vertex_Stage_Output input) : SV_TARGET
			{
				return float4(1.0, 1.0, 1.0, 1.0); // RGBA
			}

			ENDHLSL
		}
	}
}