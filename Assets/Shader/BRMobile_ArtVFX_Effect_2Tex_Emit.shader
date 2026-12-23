Shader "BRMobile/ArtVFX/Effect_2Tex_Emit" {
	Properties {
		_InstensityA ("InstensityA", Float) = 1
		_Tex01 ("Tex01", 2D) = "black" {}
		_Tex01_Instensity ("Tex01_Instensity", Float) = 1
		_Color_Tex01 ("Color_Tex01", Vector) = (0.5,0.5,0.5,1)
		[MaterialToggle] _Tex01_RGBAlpha ("Tex01_RGB/Alpha", Float) = 0
		_Tex01_PanV ("Tex01_PanV", Float) = 0
		_Tex02 ("Tex02", 2D) = "white" {}
		_Tex02_Instensity ("Tex02_Instensity", Float) = 1
		_Color_Tex02 ("Color_Tex02", Vector) = (0.5,0.5,0.5,1)
		[MaterialToggle] _Tex02_RGBAlpha ("Tex02_RGB/Alpha", Float) = 0
		_Tex02_PanV ("Tex02_PanV", Float) = 0
		_Mask_Tex ("Mask_Tex", 2D) = "white" {}
		_AlphaInstensityA ("AlphaInstensityA", Float) = 1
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
	Fallback "Diffuse"
}