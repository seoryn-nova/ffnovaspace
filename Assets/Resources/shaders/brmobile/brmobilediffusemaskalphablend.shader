Shader "BRMobile/ArtVFX/DiffuseMaskAlphaBlend" {
	Properties {
		[Enum(All,15,RGB,14)] _ColorMask ("ColorMask", Float) = 15
		_DiffuseTex ("Diffuse Texture", 2D) = "white" {}
		_MaskTex ("Mask Texture", 2D) = "black" {}
		_Color ("Main Color", Vector) = (1,1,1,1)
		_ColorIntensity ("Intensity(R:inten, G:alpha)", Vector) = (1,1,0,1)
		_UVAnim ("UVAnim(Z-Speed)", Vector) = (1,0,0,1)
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
	Fallback "BRMobile/VertexLit"
}