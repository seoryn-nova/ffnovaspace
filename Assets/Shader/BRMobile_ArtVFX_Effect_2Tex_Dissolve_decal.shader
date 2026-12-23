Shader "BRMobile/ArtVFX/Effect_2Tex_Dissolve_decal" {
	Properties {
		[Enum(UnityEngine.Rendering.CullMode)] _Cull ("Cull Mode", Float) = 0
		[Enum(Off,0,On,1)] _ZWrite2 ("ZWrite", Float) = 0
		[Enum(SrcAlpha,5,One,1,OneMinusSrcAlpha,10)] _SourceAlpha ("Source", Float) = 5
		[Enum(SrcAlpha,5,One,1,OneMinusSrcAlpha,10)] _DestAlpha ("Dest", Float) = 10
		_Tex ("Tex", 2D) = "black" {}
		_Color_Tex ("Color(RGB)", Vector) = (0.5,0.5,0.5,1)
		[MaterialToggle] _RGBAlpha ("RGB/Alpha", Float) = 0
		[MaterialToggle] _EmissiveR ("_EmissiveR", Float) = 0
		_UVAnimtex ("UVanim(XY)angle(Z)Insten(A)", Vector) = (0,0,0,5)
		_DisTex ("DisTex", 2D) = "white" {}
		_Color_DisTex ("DissolveColor", Vector) = (0.5,0.5,0.5,1)
		_UVAnimdistex ("DisUVanim+power+dissolve", Vector) = (0,0,0.1,-0.1)
		_Mask ("Mask", 2D) = "white" {}
		_Mask_Dis ("MaskDistort(XY)+MaskAnim(ZW)", Vector) = (0,0,0,0)
		_DecalColor ("Decal Color", Vector) = (0.5,0.5,0.5,1)
		_DecalMask ("Decal Mask", 2D) = "black" {}
		[MaterialToggle(ENABLE_DECAL)] _EnableDecal ("Enable Decal", Float) = 0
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
	Fallback "BRMobile/VertexLit"
}