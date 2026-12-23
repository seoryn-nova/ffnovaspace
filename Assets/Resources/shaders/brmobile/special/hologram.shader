Shader "BRMobile/ArtVFX/Hologram" {
	Properties {
		[Enum(SrcAlpha,5,One,1,OneMinusSrcAlpha,10)] _SourceAlpha ("Source", Float) = 5
		[Enum(SrcAlpha,5,One,1,OneMinusSrcAlpha,10)] _DestAlpha ("Dest", Float) = 10
		[Enum(UnityEngine.Rendering.CullMode)] _Cull ("CullMode", Float) = 2
		[Space(10)] _TintColor ("Tint Color,(RGB:Tint Color,A:WholeAlpha)", Vector) = (0,0.5,1,1)
		_RimColor ("Rim Color, (RGB:Rim Color, A:Rim Alpha Strength)", Vector) = (0,1,1,1)
		_ScanColor ("ScanColor,(RGB:Scan Color, A:Scan Alpha Strength)", Vector) = (0,1,1,0.5)
		[Space(10)] _MainTex ("Main Texture,(ST_ZW:Speed)", 2D) = "white" {}
		_SpaceSelect ("X:WorldSpace Or ClipSpace,YZ:LineDir,W:ScanDir", Vector) = (1,1,1,1)
		_LineAndGlitch ("LineWidth(XY), GlitchesOverTime(Z), GlitchStrength(W)", Vector) = (0.5,0.5,5,0.1)
		_Line ("LineAmount(XY), LineSpeed(ZW)", Vector) = (100,100,50,50)
		_Scan ("ScanRepeat(XY), ScanSpeed(ZW)", Vector) = (1,2,4,14)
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
}