Shader "BRMobile/Skybox" {
	Properties {
		_Tint ("Tint Color", Vector) = (1,1,1,1)
		_Rotation ("Rotation", Range(0, 360)) = 0
		_FrontTex ("Front (+Z)", 2D) = "white" {}
		_BackTex ("Back (-Z)", 2D) = "white" {}
		_LeftTex ("Left (+X)", 2D) = "white" {}
		_RightTex ("Right (-X)", 2D) = "white" {}
		_UpTex ("Up (+Y)", 2D) = "white" {}
		_DownTex ("Down (-Y)", 2D) = "white" {}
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