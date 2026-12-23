Shader "BRMobile/ArtVFX/Fresnel" {
	Properties {
		[Enum(SrcAlpha,5,One,1,OneMinusSrcAlpha,10)] _SourceAlpha ("Source", Float) = 5
		[Enum(SrcAlpha,5,One,1,OneMinusSrcAlpha,10, Zero, 0)] _DestAlpha ("Dest", Float) = 10
		[Enum(On,1,Off,0)] _ZWrite ("ZWrite", Float) = 0
		_MainTex ("Maintex", 2D) = "white" {}
		_MainTex_Color ("MaintexColor", Vector) = (0.5,0.5,0.5,1)
		_Maintexuv ("UV(XY)Color(Z)", Vector) = (0,0,1,0)
		_DisTex ("Distex", 2D) = "black" {}
		_FresnelColor ("FresnelColor A:0-uv 1-screenuv", Vector) = (1,1,1,1)
		_Distexuv ("UV(XY),Strength(ZW)", Vector) = (1,1,0.1,0.1)
		_Fresnel ("Threshold(XY),FresnelColor(Z) ", Vector) = (0.3,1,1,0)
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
	Fallback "Mobile/VertexLit"
}