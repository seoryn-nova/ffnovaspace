Shader "BRMobile/Special/Water" {
	Properties {
		_NormalTex0 ("Normal0", 2D) = "white" {}
		_NormalTex1 ("Normal1", 2D) = "white" {}
		_Tile ("Tile ", Vector) = (0.1,0.1,0.1,0.1)
		_SpeedXY ("SpeedXY", Vector) = (1,1,1,1)
		_CubeTex ("Reflection", Cube) = "_Skybox" {}
		_Color ("Color", Vector) = (1,1,1,1)
		_FogColor ("FogColor", Vector) = (0.19,0.42,0.75,1)
		_DiffuseLow ("DiffuseTex(Low)", 2D) = "white" {}
		_TileSpeedLow ("TileLow ", Vector) = (0.1,1,1,1)
		[MaterialToggle(NEED_FADE)] _NeedFade ("NeedFade", Float) = 1
		[VectorSliderField(Intensity,0.0,1.0,Noise,0.0,10.0,ReflectionOffsetX,0.0,2.0,ReflectionOffsetZ,0.0,2.0,0,4)] _Intensity ("", Vector) = (1,2,1,1)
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
	Fallback "BRMobile/Diffuse"
}