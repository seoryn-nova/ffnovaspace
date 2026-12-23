Shader "BRMobile/ArtVFX/Effect_DissolveFresnelPanU" {
	Properties {
		[Enum(UnityEngine.Rendering.CullMode)] _Cull ("Cull Mode", Float) = 0
		[Enum(Off, 0, On, 1)] _ZWrite2 ("ZWrite", Float) = 0
		[Enum(SrcAlpha, 5, One, 1, OneMinusSrcAlpha, 10)] _SourceAlpha ("Source", Float) = 5
		[Enum(SrcAlpha, 5, One, 1, OneMinusSrcAlpha, 10)] _DestAlpha ("Dest", Float) = 10
		[Enum(All, 15, RGB, 14)] _ColorMask ("ColorMask", Float) = 15
		_Tex ("Diffuse", 2D) = "black" {}
		_Color_Tex ("Color(RGB)", Vector) = (0.5,0.5,0.5,1)
		_EmissTex ("Emiss Tex", 2D) = "black" {}
		_EmissTex_Color ("Emiss_Tex_Color", Vector) = (0.5,0.5,0.5,1)
		_UVAnimtex ("EmissUVanim(XY)Intensity(Z)Reverse Rim(w, 0 or 1)", Vector) = (0,0,1,0)
		_DisTex ("DistortTex + Dissolve", 2D) = "white" {}
		_UVAnimdistex ("DisUVanim+power(zw)", Vector) = (0,0,0.1,0.1)
		[MaterialToggle] _HardEdge ("HardEdge", Float) = 0
		_Degree ("Dissolve Amount", Range(-1.1, 1.1)) = -1.1
		_EdgeColor ("Dissolve Color, A:Width", Vector) = (1,1,1,0.1)
		_RimPower ("Rim Power", Range(0.1, 30)) = 4
		_RimIntensity ("Rim Intensity", Range(0, 2)) = 1
		[MaterialToggle(SECOND_UV_ON)] _SecondUV ("Use Second UV", Float) = 0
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