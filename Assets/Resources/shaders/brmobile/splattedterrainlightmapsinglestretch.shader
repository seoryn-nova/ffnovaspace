Shader "BRMobile/SplattedTerrainLightmapSingleStretch" {
	Properties {
		_Color ("Tint Color", Vector) = (1,1,1,1)
		_ColorLow ("Tint Color(Low)", Vector) = (1,1,1,1)
		_MaskMap ("Mask Map (RGBA)", 2D) = "black" {}
		_Splat1Map ("Layer 1 (R)", 2D) = "white" {}
		_Splat2Map ("Layer 2 (G)", 2D) = "white" {}
		_Splat3Map ("Layer 3 (B)", 2D) = "white" {}
		_SplatMap_uvScale ("Tiling", Vector) = (1,1,1,1)
		_SplatLightMap ("Lightmap", 2D) = "white" {}
		_SplatLightMapWithoutShadow ("LightmapWithoutShadow", 2D) = "white" {}
		_ShadowBlob ("ShadowBlob", 2D) = "white" {}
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